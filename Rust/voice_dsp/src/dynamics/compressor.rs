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
    let mut envelope = Envelope::new(sample_rate, settings)?;
    Ok(samples
        .iter()
        .map(|&sample| envelope.push(sample))
        .collect())
}

pub(crate) struct Envelope {
    settings: Compressor,
    lower_knee: f64,
    upper_knee: f64,
    ratio_factor: f64,
    attack_step: f64,
    release_step: f64,
    envelope: f64,
    started: bool,
}

impl Envelope {
    pub(crate) fn new(sample_rate: f64, settings: Compressor) -> Result<Self> {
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
        Ok(Self {
            settings,
            lower_knee: threshold_db - knee_width_db / 2.0,
            upper_knee: threshold_db + knee_width_db / 2.0,
            ratio_factor: 1.0 - 1.0 / ratio,
            attack_step: 1.0 / ((attack_ms * sample_rate / 1000.0) as usize).max(1) as f64,
            release_step: 1.0 / ((release_ms * sample_rate / 1000.0) as usize).max(1) as f64,
            envelope: 0.0,
            started: false,
        })
    }

    pub(crate) fn push(&mut self, sample: f64) -> f64 {
        let Compressor {
            threshold_db,
            knee_width_db,
            ..
        } = self.settings;
        let level_db = 20.0 * (sample.abs() + 1e-10).log10();
        let reduction = if level_db > self.upper_knee {
            (level_db - threshold_db) * self.ratio_factor
        } else if level_db >= self.lower_knee {
            (level_db - threshold_db + knee_width_db / 2.0).powi(2) / (2.0 * knee_width_db)
                * self.ratio_factor
        } else {
            0.0
        };
        // The first sample of the take starts with zero reduction.
        if self.started {
            self.envelope = if reduction > self.envelope {
                reduction.min(self.envelope + self.attack_step)
            } else {
                reduction.max(self.envelope - self.release_step)
            };
        }
        self.started = true;
        sample * 10f64.powf(-self.envelope / 20.0)
    }
}
