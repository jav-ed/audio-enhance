//! Pause reducer: lowers the pauses by `depth_db`, after tone matching and the rumble cut.
//! It follows the voice's level with soft edges and holds 75 ms before and after
//! every word, so word endings and breaths stay. Offline, so the hold also reaches
//! back before each word starts.

use crate::error::Result;
use crate::filters::moving::{moving_maximum, moving_mean};

pub const DEPTH_DB: f64 = 10.0;
// At the -23 LUFS working level: below -50 dBFS is a pause, above -40 dBFS speech.
const PAUSE_DBFS: f64 = -50.0;
const SPEECH_DBFS: f64 = -40.0;
const LEVEL_WINDOW_SECONDS: f64 = 0.01;
const HOLD_SECONDS: f64 = 0.15;
const FADE_SECONDS: f64 = 0.02;

/// Neighbors required around a tile for the three centered windows.
pub fn context_samples(sample_rate: f64) -> (usize, usize) {
    [LEVEL_WINDOW_SECONDS, HOLD_SECONDS, FADE_SECONDS]
        .into_iter()
        .map(|seconds| (seconds * sample_rate).round() as usize)
        .fold((0, 0), |(left, right), size| {
            (left + size / 2, right + size - size / 2 - 1)
        })
}

pub fn reduce_pauses(samples: &[f64], sample_rate: f64, depth_db: f64) -> Result<Vec<f64>> {
    let window = |seconds: f64| (seconds * sample_rate).round() as usize;
    let power: Vec<f64> = samples.iter().map(|x| x * x).collect();
    let speaking: Vec<f64> = moving_mean(&power, window(LEVEL_WINDOW_SECONDS))?
        .into_iter()
        .map(|mean| {
            // The running sum drifts a hair below zero in silence (-7e-17 seen on an old
            // recitation with digital silence); power cannot be negative, and log10 of a
            // negative mean is NaN. Takes that never drifted keep identical output.
            let level = 10.0 * (mean.max(0.0) + 1e-20).log10();
            ((level - PAUSE_DBFS) / (SPEECH_DBFS - PAUSE_DBFS)).clamp(0.0, 1.0)
        })
        .collect();
    let held = moving_maximum(&speaking, window(HOLD_SECONDS))?;
    let weight = moving_mean(&held, window(FADE_SECONDS))?;
    let floor = 10f64.powf(-depth_db / 20.0);
    Ok(samples
        .iter()
        .zip(weight)
        .map(|(&x, w)| x * (w + (1.0 - w) * floor))
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;

    // Regression: an old recitation (loud, then digital silence) made the running
    // power mean drift below zero and the whole chain fail on NaN.
    #[test]
    fn digital_silence_after_speech_stays_finite() {
        let rate = 48_000.0;
        // Deterministic noise over a wide level range, like speech.
        let mut state: u64 = 4;
        let mut samples: Vec<f64> = (0..48_000)
            .map(|i| {
                state = state
                    .wrapping_mul(6364136223846793005)
                    .wrapping_add(1442695040888963407);
                let noise = (state >> 11) as f64 / (1u64 << 53) as f64 - 0.5;
                noise * 10f64.powf(-3.0 * (4_799 - i % 4_800) as f64 / 4_800.0)
            })
            .collect();
        samples.extend(std::iter::repeat_n(0.0, 48_000));
        let power: Vec<f64> = samples.iter().map(|x| x * x).collect();
        let drift = moving_mean(&power, 480).unwrap();
        assert!(
            drift.iter().any(|&m| m < 0.0),
            "the fixture no longer drifts below zero, so it no longer tests the regression"
        );
        let reduced = reduce_pauses(&samples, rate, DEPTH_DB).unwrap();
        assert!(reduced.iter().all(|x| x.is_finite()));
    }
}
