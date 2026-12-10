//! ITU-R BS.1770 integrated loudness of a mono signal, computed the way pyloudnorm
//! computes it (its K-weighting coefficients and block arithmetic), so the Python
//! and Rust chains land on the same LUFS.

use crate::error::{DspError, Result};
use crate::filters::{sos::Cascade, sos_filter, Section};

const BLOCK_SECONDS: f64 = 0.4;
const STEP: f64 = 0.25;
const ABSOLUTE_GATE_LUFS: f64 = -70.0;
const RELATIVE_GATE_LU: f64 = -10.0;

pub fn integrated_lufs(samples: &[f64], sample_rate: f64) -> Result<f64> {
    if (samples.len() as f64) < BLOCK_SECONDS * sample_rate {
        return Err(DspError::new(format!(
            "Could not measure loudness: needs at least {BLOCK_SECONDS} s of audio, got {:.3} s.",
            samples.len() as f64 / sample_rate
        )));
    }
    let weighted = k_weighted(samples, sample_rate);

    let duration = samples.len() as f64 / sample_rate;
    let block_count = blocks_for(duration);
    let block_energy: Vec<f64> = (0..block_count)
        .map(|j| {
            let (lower, upper) = block_bounds(j, sample_rate, weighted.len());
            weighted[lower.min(upper)..upper]
                .iter()
                .map(|x| x * x)
                .sum::<f64>()
                / (BLOCK_SECONDS * sample_rate)
        })
        .collect();
    let mut gate = LoudnessGate::default();
    gate.push(&block_energy);
    gate.start_relative()?;
    gate.push(&block_energy);
    gate.finish()
}

/// Scale to `target_lufs`. A gain has no peak guarantee: run a limiter after it.
pub fn normalize(samples: &[f64], sample_rate: f64, target_lufs: f64) -> Result<Vec<f64>> {
    let gain = gain_to(integrated_lufs(samples, sample_rate)?, target_lufs);
    Ok(samples.iter().map(|x| x * gain).collect())
}

/// The BS.1770 K-weighted signal, which loudness range and loudness curves build on.
pub fn k_weighted(samples: &[f64], sample_rate: f64) -> Vec<f64> {
    sos_filter(&k_weighting(sample_rate), samples)
}

pub fn gain_to(measured_lufs: f64, target_lufs: f64) -> f64 {
    10f64.powf((target_lufs - measured_lufs) / 20.0)
}

fn blocks_for(duration: f64) -> usize {
    ((duration - BLOCK_SECONDS) / (BLOCK_SECONDS * STEP)).round_ties_even() as usize + 1
}

fn block_bounds(index: usize, sample_rate: f64, length: usize) -> (usize, usize) {
    let lower = (BLOCK_SECONDS * (index as f64 * STEP) * sample_rate) as usize;
    let upper = ((BLOCK_SECONDS * (index as f64 * STEP + 1.0) * sample_rate) as usize).min(length);
    (lower.min(upper), upper)
}

/// K-weighted 400 ms energies from successive PCM blocks. Retains only the samples
/// needed by the next overlapping window. The caller can spool the energies for replay.
pub struct EnergyScan {
    filter: Cascade,
    sample_rate: f64,
    length: usize,
    blocks: usize,
    next: usize,
    offset: usize,
    weighted: Vec<f64>,
}

impl EnergyScan {
    pub fn new(length: usize, sample_rate: f64) -> Result<Self> {
        if (length as f64) < BLOCK_SECONDS * sample_rate {
            return Err(DspError::new(format!(
                "Could not measure loudness: needs at least {BLOCK_SECONDS} s of audio, got {:.3} s.",
                length as f64 / sample_rate
            )));
        }
        Ok(Self {
            filter: Cascade::new(&k_weighting(sample_rate)),
            sample_rate,
            length,
            blocks: blocks_for(length as f64 / sample_rate),
            next: 0,
            offset: 0,
            weighted: Vec::new(),
        })
    }

    pub fn push(&mut self, samples: impl Iterator<Item = f64>) -> Vec<f64> {
        self.weighted
            .extend(samples.map(|sample| self.filter.push(sample)));
        let mut energies = Vec::new();
        while self.next < self.blocks {
            let (lower, upper) = block_bounds(self.next, self.sample_rate, self.length);
            if upper > self.offset + self.weighted.len() {
                let keep = lower - self.offset;
                let remaining = self.weighted.len() - keep;
                self.weighted.copy_within(keep.., 0);
                self.weighted.truncate(remaining);
                self.offset = lower;
                return energies;
            }
            let energy = self.weighted[lower - self.offset..upper - self.offset]
                .iter()
                .map(|x| x * x)
                .sum::<f64>()
                / (BLOCK_SECONDS * self.sample_rate);
            energies.push(energy);
            self.next += 1;
        }
        self.offset += self.weighted.len();
        self.weighted.clear();
        energies
    }
}

/// The two BS.1770 gates. Push the same block energies in order on each pass.
#[derive(Default)]
pub struct LoudnessGate {
    sum: f64,
    count: usize,
    relative: Option<f64>,
}

impl LoudnessGate {
    pub fn push(&mut self, energies: &[f64]) {
        for &energy in energies {
            let level = energy_lufs(energy);
            let keep = match self.relative {
                Some(gate) => level > gate && level > ABSOLUTE_GATE_LUFS,
                None => level >= ABSOLUTE_GATE_LUFS,
            };
            if keep {
                self.sum += energy;
                self.count += 1;
            }
        }
    }

    pub fn start_relative(&mut self) -> Result<()> {
        if self.count == 0 {
            return Err(DspError::new(
                "Could not measure loudness: every 400 ms block is below -70 LUFS (silent audio).",
            ));
        }
        self.relative = Some(energy_lufs(self.sum / self.count as f64) + RELATIVE_GATE_LU);
        self.sum = 0.0;
        self.count = 0;
        Ok(())
    }

    pub fn finish(&self) -> Result<f64> {
        if self.relative.is_none() || self.count == 0 {
            return Err(DspError::new(
                "Could not measure loudness: no blocks cleared the relative gate.",
            ));
        }
        Ok(energy_lufs(self.sum / self.count as f64))
    }
}

fn energy_lufs(energy: f64) -> f64 {
    -0.691 + 10.0 * energy.log10()
}

// pyloudnorm's two K-weighting stages: a +4 dB high shelf at 1500 Hz (Q 1/sqrt 2),
// then a high-pass at 38 Hz (Q 0.5), both from the RBJ formulas at this rate.
fn k_weighting(sample_rate: f64) -> [Section; 2] {
    let omega = |fc: f64| 2.0 * std::f64::consts::PI * fc / sample_rate;

    let (w0, a) = (omega(1500.0), 10f64.powf(4.0 / 40.0));
    let (cos, alpha) = (w0.cos(), w0.sin() / (2.0 * std::f64::consts::FRAC_1_SQRT_2));
    let two_sqrt_a_alpha = 2.0 * a.sqrt() * alpha;
    let shelf = Section::from_raw(
        [
            a * ((a + 1.0) + (a - 1.0) * cos + two_sqrt_a_alpha),
            -2.0 * a * ((a - 1.0) + (a + 1.0) * cos),
            a * ((a + 1.0) + (a - 1.0) * cos - two_sqrt_a_alpha),
        ],
        [
            (a + 1.0) - (a - 1.0) * cos + two_sqrt_a_alpha,
            2.0 * ((a - 1.0) - (a + 1.0) * cos),
            (a + 1.0) - (a - 1.0) * cos - two_sqrt_a_alpha,
        ],
    );

    let w0 = omega(38.0);
    let (cos, alpha) = (w0.cos(), w0.sin() / (2.0 * 0.5));
    let high_pass = Section::from_raw(
        [(1.0 + cos) / 2.0, -(1.0 + cos), (1.0 + cos) / 2.0],
        [1.0 + alpha, -2.0 * cos, 1.0 - alpha],
    );
    [shelf, high_pass]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn block_meter_replays_the_same_gate_windows_as_the_take_meter() {
        let rate = 48_000.0;
        // The last loudness window is partial. Split across its start and end.
        let input: Vec<f64> = (0..43_037)
            .map(|i| {
                let amplitude = if (16_000..28_000).contains(&i) {
                    0.05
                } else {
                    0.4
                };
                amplitude * (0.017 * i as f64).sin()
            })
            .collect();
        let direct = integrated_lufs(&input, rate).unwrap();
        let mut meter = EnergyScan::new(input.len(), rate).unwrap();
        let mut gate = LoudnessGate::default();
        let mut energy = Vec::new();
        for block in input.chunks(977) {
            let next = meter.push(block.iter().copied());
            gate.push(&next);
            energy.extend(next);
        }
        gate.start_relative().unwrap();
        gate.push(&energy);
        assert_eq!(direct, gate.finish().unwrap());
    }
}
