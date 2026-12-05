//! ITU-R BS.1770 integrated loudness of a mono signal, computed the way pyloudnorm
//! computes it (its K-weighting coefficients and block arithmetic), so the Python
//! and Rust chains land on the same LUFS.

use crate::error::{DspError, Result};
use crate::filters::{sos_filter, Section};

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
    let block_count =
        ((duration - BLOCK_SECONDS) / (BLOCK_SECONDS * STEP)).round_ties_even() as usize + 1;
    let block_energy: Vec<f64> = (0..block_count)
        .map(|j| {
            let lower = (BLOCK_SECONDS * (j as f64 * STEP) * sample_rate) as usize;
            let upper = ((BLOCK_SECONDS * (j as f64 * STEP + 1.0) * sample_rate) as usize)
                .min(weighted.len());
            weighted[lower.min(upper)..upper]
                .iter()
                .map(|x| x * x)
                .sum::<f64>()
                / (BLOCK_SECONDS * sample_rate)
        })
        .collect();
    let loudness = |energy: f64| -0.691 + 10.0 * energy.log10();

    let above_absolute: Vec<f64> = block_energy
        .iter()
        .copied()
        .filter(|&z| loudness(z) >= ABSOLUTE_GATE_LUFS)
        .collect();
    if above_absolute.is_empty() {
        return Err(DspError::new(
            "Could not measure loudness: every 400 ms block is below -70 LUFS (silent audio).",
        ));
    }
    let relative_gate = loudness(mean(&above_absolute)) + RELATIVE_GATE_LU;
    let gated: Vec<f64> = block_energy
        .iter()
        .copied()
        .filter(|&z| loudness(z) > relative_gate && loudness(z) > ABSOLUTE_GATE_LUFS)
        .collect();
    Ok(loudness(mean(&gated)))
}

/// Scale to `target_lufs`. A gain has no peak guarantee: run a limiter after it.
pub fn normalize(samples: &[f64], sample_rate: f64, target_lufs: f64) -> Result<Vec<f64>> {
    let gain = 10f64.powf((target_lufs - integrated_lufs(samples, sample_rate)?) / 20.0);
    Ok(samples.iter().map(|x| x * gain).collect())
}

/// The BS.1770 K-weighted signal, which loudness range and loudness curves build on.
pub fn k_weighted(samples: &[f64], sample_rate: f64) -> Vec<f64> {
    sos_filter(&k_weighting(sample_rate), samples)
}

fn mean(values: &[f64]) -> f64 {
    values.iter().sum::<f64>() / values.len() as f64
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
