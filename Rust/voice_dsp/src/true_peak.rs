//! True peak: 4x oversampled peak detection and a limiter that holds a true-peak
//! ceiling. Port of the Python `stages/true_peak.py` (in git history), whose oversampling is SciPy's
//! `resample_poly(x, 4, 1)`: the same 81-tap Kaiser-windowed (beta 5) low-pass,
//! computed here phase by phase so a long file never needs 4x its samples in memory.

use std::collections::VecDeque;

use crate::error::{DspError, Result};

const OVERSAMPLE: usize = 4;
// SciPy's half length for up = 4: 10 taps per phase on each side.
const HALF_LENGTH: usize = 10 * OVERSAMPLE;
const KAISER_BETA: f64 = 5.0;
// Gain changes can create a small new overshoot; a few passes settle it.
pub const MAX_PASSES: usize = 4;
const SAFETY_DB: f64 = 0.02;

/// For each sample, the largest absolute value among its 4 oversampled points.
pub fn oversampled_peaks(samples: &[f64]) -> Vec<f64> {
    let taps = interpolation_taps();
    (0..samples.len())
        .map(|index| peak_at(samples, index, &taps))
        .collect()
}

pub const PEAK_CONTEXT: usize = HALF_LENGTH / OVERSAMPLE;

fn peak_at(samples: &[f64], index: usize, taps: &[f64]) -> f64 {
    let first = index.saturating_sub(PEAK_CONTEXT);
    let last = (index + PEAK_CONTEXT + 1).min(samples.len());
    let skipped = index + PEAK_CONTEXT + 1 - last;
    (0..OVERSAMPLE)
        .map(|phase| {
            // Output 4i + p uses taps p, p + 4, ... against samples i + 10, i + 9, ...
            taps.iter()
                .skip(phase + skipped * OVERSAMPLE)
                .step_by(OVERSAMPLE)
                .zip(samples[first..last].iter().rev())
                .fold(0.0, |sum, (tap, sample)| sum + tap * sample)
                .abs()
        })
        .fold(0.0, f64::max)
}

pub fn true_peak_db(samples: &[f64]) -> Result<f64> {
    let peak = oversampled_peaks(samples).into_iter().fold(0.0, f64::max);
    if peak == 0.0 {
        return Err(DspError::new(
            "Could not measure true peak: the signal is digital silence.",
        ));
    }
    Ok(20.0 * peak.log10())
}

/// Lower the gain around every over until the true peak is at or below the ceiling.
pub fn limit(
    samples: &[f64],
    sample_rate: f64,
    ceiling_dbtp: f64,
    hold_ms: f64,
) -> Result<Vec<f64>> {
    let limiter = Limiter::new(sample_rate, ceiling_dbtp, hold_ms);
    let mut limited = samples.to_vec();
    for _ in 0..MAX_PASSES {
        let peaks = limiter.peaks(&limited);
        if peaks.iter().fold(0.0, |a: f64, &b| a.max(b)) <= limiter.ceiling {
            return Ok(limited);
        }
        limiter.attenuate_with_peaks(&mut limited, &peaks);
    }
    let final_db = true_peak_db(&limited)?;
    if final_db <= ceiling_dbtp {
        return Ok(limited);
    }
    Err(DspError::new(format!(
        "True-peak limiting did not reach {ceiling_dbtp:+.1} dBTP in {MAX_PASSES} passes (still {final_db:+.2} dBTP). \
         The input likely has extreme isolated spikes; inspect it with `audio-enhance analyze`."
    )))
}

/// One limiter pass. Tiled callers compute every tile from the unchanged pass
/// input and provide `context_samples` neighbors on both sides.
pub struct Limiter {
    taps: Vec<f64>,
    target: f64,
    ceiling: f64,
    radius: usize,
    peak_bound: f64,
}

impl Limiter {
    pub fn new(sample_rate: f64, ceiling_dbtp: f64, hold_ms: f64) -> Self {
        let taps = interpolation_taps();
        let peak_bound = (0..OVERSAMPLE)
            .map(|phase| {
                taps.iter()
                    .skip(phase)
                    .step_by(OVERSAMPLE)
                    .map(|x| x.abs())
                    .sum::<f64>()
            })
            .fold(0.0, f64::max)
            * (1.0 + 1e-12);
        Self {
            taps,
            peak_bound,
            target: 10f64.powf((ceiling_dbtp - SAFETY_DB) / 20.0),
            ceiling: 10f64.powf(ceiling_dbtp / 20.0),
            // Lookahead and hold use the same radius.
            radius: ((sample_rate * hold_ms / 1000.0) as usize).max(1),
        }
    }

    pub fn context_samples(&self) -> usize {
        PEAK_CONTEXT + 2 * self.radius
    }

    pub fn exceeds_ceiling(&self, samples: &[f64], from: usize, count: usize) -> bool {
        let peak = samples.iter().map(|x| x.abs()).fold(0.0, f64::max);
        peak * self.peak_bound > self.ceiling
            && (from..from + count).any(|i| peak_at(samples, i, &self.taps) > self.ceiling)
    }

    pub fn max_peak(&self, samples: &[f64], from: usize, count: usize) -> f64 {
        (from..from + count)
            .map(|index| peak_at(samples, index, &self.taps))
            .fold(0.0, f64::max)
    }

    pub fn bounded_gain(&self, gain: f64, peak: f64) -> f64 {
        gain.min(self.target / peak)
    }

    fn peaks(&self, samples: &[f64]) -> Vec<f64> {
        (0..samples.len())
            .map(|index| peak_at(samples, index, &self.taps))
            .collect()
    }

    pub fn attenuate(&self, samples: &mut [f64]) {
        let peaks = self.peaks(samples);
        self.attenuate_with_peaks(samples, &peaks);
    }

    fn attenuate_with_peaks(&self, samples: &mut [f64], peaks: &[f64]) {
        let gain: Vec<f64> = window_maximum(peaks, self.radius)
            .into_iter()
            .map(|nearby| (self.target / nearby.max(1e-12)).min(1.0))
            .collect();
        // Every gain in the smoothed window already covers its center sample.
        for (value, gain) in samples.iter_mut().zip(window_mean(&gain, self.radius)) {
            *value *= gain;
        }
    }
}

// SciPy firwin(81, 0.25, window=("kaiser", 5.0)) scaled to unit DC gain, times 4.
fn interpolation_taps() -> Vec<f64> {
    let count = 2 * HALF_LENGTH + 1;
    let center = HALF_LENGTH as f64;
    let cutoff = 1.0 / OVERSAMPLE as f64;
    let raw: Vec<f64> = (0..count)
        .map(|n| {
            let m = n as f64 - center;
            let sinc = if m == 0.0 {
                1.0
            } else {
                (std::f64::consts::PI * cutoff * m).sin() / (std::f64::consts::PI * cutoff * m)
            };
            let window = bessel_i0(KAISER_BETA * (1.0 - (m / center).powi(2)).sqrt())
                / bessel_i0(KAISER_BETA);
            cutoff * sinc * window
        })
        .collect();
    let sum: f64 = raw.iter().sum();
    raw.iter()
        .map(|tap| tap / sum * OVERSAMPLE as f64)
        .collect()
}

fn bessel_i0(x: f64) -> f64 {
    let (mut sum, mut term, mut k) = (1.0, 1.0, 1.0);
    while term > 1e-17 * sum {
        term *= (x / (2.0 * k)).powi(2);
        sum += term;
        k += 1.0;
    }
    sum
}

// Maximum over [i - radius, i + radius]; outside the signal counts as 0 (SciPy's
// maximum_filter1d with mode="constant").
fn window_maximum(values: &[f64], radius: usize) -> Vec<f64> {
    let mut output = Vec::with_capacity(values.len());
    let mut candidates: VecDeque<usize> = VecDeque::new();
    let mut next = 0;
    for index in 0..values.len() {
        while next < values.len() && next <= index + radius {
            while candidates
                .back()
                .is_some_and(|&back| values[back] <= values[next])
            {
                candidates.pop_back();
            }
            candidates.push_back(next);
            next += 1;
        }
        while candidates
            .front()
            .is_some_and(|&front| front + radius < index)
        {
            candidates.pop_front();
        }
        output.push(values[candidates[0]].max(0.0));
    }
    output
}

// Mean over [i - radius, i + radius], edges repeated (uniform_filter1d, mode="nearest").
fn window_mean(values: &[f64], radius: usize) -> Vec<f64> {
    let length = values.len() as isize;
    let at = |index: isize| values[index.clamp(0, length - 1) as usize];
    let width = (2 * radius + 1) as f64;
    let radius = radius as isize;
    let mut sum: f64 = (-radius..=radius).map(at).sum();
    let mut output = Vec::with_capacity(values.len());
    for index in 0..length {
        output.push(sum / width);
        sum += at(index + radius + 1) - at(index - radius);
    }
    output
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn tile_neighbors_preserve_one_limiter_pass_across_block_boundaries() {
        let limiter = Limiter::new(48_000.0, -1.0, 5.0);
        let mut input: Vec<f64> = (0..9000).map(|i| 0.2 * (0.13 * i as f64).sin()).collect();
        input[0] = 1.1;
        input[1199] = -1.2;
        input[1201] = 1.1;
        input[8999] = -1.1;
        let mut direct = input.clone();
        limiter.attenuate(&mut direct);
        for start in (0..input.len()).step_by(1200) {
            let end = (start + 1200).min(input.len());
            let left = start.saturating_sub(limiter.context_samples());
            let right = (end + limiter.context_samples()).min(input.len());
            let mut tile = input[left..right].to_vec();
            limiter.attenuate(&mut tile);
            for (&actual, &expected) in tile[start - left..end - left]
                .iter()
                .zip(&direct[start..end])
            {
                assert!(
                    (actual - expected).abs() < 1e-12,
                    "tile {start}: {actual} vs {expected}"
                );
            }
        }
    }
}
