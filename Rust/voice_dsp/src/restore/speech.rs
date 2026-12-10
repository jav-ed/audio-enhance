//! Which parts of a take are speech: 50 ms frames within 20 dB of the loudest frame.

use crate::error::{DspError, Result};

const FRAME_SECONDS: f64 = 0.05;
pub const SPEECH_RANGE_DB: f64 = 20.0;

pub fn frame_samples(sample_rate: f64) -> usize {
    (sample_rate * FRAME_SECONDS).round() as usize
}

pub fn frame_level(samples: &[f64]) -> f64 {
    10.0 * (samples.iter().map(|x| x * x).sum::<f64>() / samples.len() as f64 + 1e-20).log10()
}

/// One flag per sample of the whole frames; a trailing partial frame is left out.
pub fn speech_mask(samples: &[f64], sample_rate: f64) -> Result<Vec<bool>> {
    let frame = frame_samples(sample_rate);
    let levels: Vec<f64> = samples.chunks_exact(frame).map(frame_level).collect();
    let loudest = levels.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    if levels.is_empty() || loudest <= 10.0 * 1e-20f64.log10() {
        return Err(DspError::new(
            "Cannot find speech: the take is shorter than one 50 ms frame or silent.",
        ));
    }
    Ok(levels
        .iter()
        .flat_map(|&level| std::iter::repeat_n(level > loudest - SPEECH_RANGE_DB, frame))
        .collect())
}

/// The samples where `mask` is true; `samples` may be longer than the mask.
pub fn speech_samples(samples: &[f64], mask: &[bool]) -> Result<Vec<f64>> {
    if samples.len() < mask.len() {
        return Err(DspError::new(format!(
            "The speech mask covers {} samples but the signal has only {}.",
            mask.len(),
            samples.len()
        )));
    }
    Ok(samples
        .iter()
        .zip(mask)
        .filter(|(_, &keep)| keep)
        .map(|(&x, _)| x)
        .collect())
}
