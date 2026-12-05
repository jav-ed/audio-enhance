//! Port of `filters.compress_audio`. Its detector reads each sample's own level and
//! its gain moves at most 1 dB per attack (or release) time. That is unusual, but it
//! is the sound the owner approved, so it is kept exactly.

use crate::error::{DspError, Result};

#[derive(Debug, Clone, Copy)]
pub struct Compressor {
    pub threshold_db: f64,
    pub ratio: f64,
    pub knee_width_db: f64,
    pub attack_ms: f64,
    pub release_ms: f64,
}

pub fn compress(samples: &[f64], sample_rate: f64, settings: Compressor) -> Result<Vec<f64>> {
    let Compressor {
        threshold_db,
        ratio,
        knee_width_db,
        attack_ms,
        release_ms,
    } = settings;
    if ratio <= 1.0 {
        return Err(DspError::new(format!(
            "Compression ratio must exceed 1.0, got {ratio}."
        )));
    }
    if knee_width_db <= 0.0 {
        return Err(DspError::new(format!(
            "Compression knee must be positive, got {knee_width_db} dB."
        )));
    }

    let lower_knee = threshold_db - knee_width_db / 2.0;
    let upper_knee = threshold_db + knee_width_db / 2.0;
    let ratio_factor = 1.0 - 1.0 / ratio;
    let attack_step = 1.0 / ((attack_ms * sample_rate / 1000.0) as usize).max(1) as f64;
    let release_step = 1.0 / ((release_ms * sample_rate / 1000.0) as usize).max(1) as f64;

    let mut output = Vec::with_capacity(samples.len());
    // Python starts its envelope at 0 for the first sample and smooths from the
    // second one on; the same here.
    let mut envelope = 0.0;
    for (index, &sample) in samples.iter().enumerate() {
        let level_db = 20.0 * (sample.abs() + 1e-10).log10();
        let reduction = if level_db > upper_knee {
            (level_db - threshold_db) * ratio_factor
        } else if level_db >= lower_knee {
            (level_db - threshold_db + knee_width_db / 2.0).powi(2) / (2.0 * knee_width_db)
                * ratio_factor
        } else {
            0.0
        };
        if index > 0 {
            envelope = if reduction > envelope {
                reduction.min(envelope + attack_step)
            } else {
                reduction.max(envelope - release_step)
            };
        }
        output.push(sample * 10f64.powf(-envelope / 20.0));
    }
    Ok(output)
}
