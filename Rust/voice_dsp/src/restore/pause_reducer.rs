//! Pause reducer: lowers the pauses by `depth_db`, after the denoiser and tone match.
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

pub fn reduce_pauses(samples: &[f64], sample_rate: f64, depth_db: f64) -> Result<Vec<f64>> {
    let window = |seconds: f64| (seconds * sample_rate).round() as usize;
    let power: Vec<f64> = samples.iter().map(|x| x * x).collect();
    let speaking: Vec<f64> = moving_mean(&power, window(LEVEL_WINDOW_SECONDS))?
        .into_iter()
        .map(|mean| {
            let level = 10.0 * (mean + 1e-20).log10();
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
