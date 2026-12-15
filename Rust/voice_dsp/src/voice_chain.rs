//! Natural, chosen on 2026-12-15. It keeps chain E without its mud cut
//! (dropped the same day: on the gain-0 reference take it deepened a natural dip at
//! 250 Hz and took warmth).
//!
//! It runs around the denoiser:
//! 1. `level_for_processing`: one working loudness, so every threshold after it
//!    means the same for a quiet or a hot take.
//! 2. DPDFNet-8 (or the faster DPDFNet-2) with its attenuation capped (`denoise`),
//!    then tone matching.
//! 3. `apply_voice_chain`: rumble cut, optional pause reduction, dynamics, EQ and delivery.

use crate::dynamics::{compressor::Envelope, de_esser::DeEsser, Compressor};
use crate::error::{DspError, Result};
use crate::filters::{butterworth, eq, sos::Cascade};
use crate::{loudness, restore::pause_reducer, true_peak};

pub const WORKING_LUFS: f64 = -23.0;
// A full-strength denoise sounded "watery" in prior art (CrispVoice); 18 dB still drops
// the pauses well down while leaving word endings and breaths intact.
pub const DENOISE_ATTENUATION_LIMIT_DB: f32 = 18.0;
// -16 LUFS mono: Apple Podcasts' target, and about -13 LUFS once a platform plays it on
// two speakers, at or above YouTube's -14. See Voice_Workflow/gain_Levels.md and goal.md.
pub const DELIVERY_LUFS: f64 = -16.0;
pub const CEILING_DBTP: f64 = -1.0;
pub const LIMITER_HOLD_MS: f64 = 5.0;

/// Bring the take to the working loudness. Returns f32, like the Python step, since
/// the denoiser works in f32.
pub fn level_for_processing(samples: &[f32], sample_rate: f64) -> Result<Vec<f32>> {
    validate(samples)?;
    let working: Vec<f64> = samples.iter().map(|&x| x as f64).collect();
    let leveled = loudness::normalize(&working, sample_rate, WORKING_LUFS)?;
    Ok(leveled.into_iter().map(|x| x as f32).collect())
}

/// Run once per take, before pause detection. Rumble can hold the detector open.
pub fn rumble_filter(sample_rate: f64) -> Result<Cascade> {
    Ok(Cascade::new(&butterworth::high_pass(2, 70.0, sample_rate)?))
}

/// Input is at working level, with tone already matched when denoised.
pub fn apply_voice_chain(
    mut samples: Vec<f64>,
    denoised: bool,
    sample_rate: f64,
    target_lufs: f64,
    ceiling_dbtp: f64,
) -> Result<Vec<f32>> {
    validate(&samples)?;
    let mut rumble = rumble_filter(sample_rate)?;
    for sample in &mut samples {
        *sample = rumble.push(*sample);
    }
    if denoised {
        samples = pause_reducer::reduce_pauses(&samples, sample_rate, pause_reducer::DEPTH_DB)?;
    }
    let mut stages = VoiceStages::new(sample_rate)?;
    let working = stages.process(&samples);
    // Deliver: loudness target first, then the true-peak ceiling, since a LUFS gain has
    // no peak guarantee of its own.
    let working = loudness::normalize(&working, sample_rate, target_lufs)?;
    let working = true_peak::limit(&working, sample_rate, ceiling_dbtp, LIMITER_HOLD_MS)?;
    Ok(working.into_iter().map(|x| x as f32).collect())
}

/// Stateful voice filters and dynamics, after the rumble cut and any pause reduction.
pub struct VoiceStages {
    leveling: Envelope,
    sibilance: DeEsser,
    clarity: Cascade,
}

impl VoiceStages {
    pub fn new(sample_rate: f64) -> Result<Self> {
        // The choice of bands and dynamics is documented in the Voice_Workflow investigation.
        let leveling = Envelope::new(
            sample_rate,
            Compressor {
                threshold_db: -22.0,
                ratio: 2.0,
                knee_width_db: 10.0,
                attack_ms: 12.0,
                release_ms: 120.0,
            },
        )?;
        let sibilance = DeEsser::new(sample_rate, 4500.0, 8500.0, -36.0, 4.0)?;
        let clarity = Cascade::new(&[
            eq::peaking_section(sample_rate, 3200.0, 2.5, 0.8)?,
            eq::high_shelf_section(sample_rate, 10000.0, 2.0, 1.0)?,
        ]);
        Ok(Self {
            leveling,
            sibilance,
            clarity,
        })
    }

    pub fn process(&mut self, samples: &[f64]) -> Vec<f64> {
        samples
            .iter()
            .map(|&sample| {
                let sample = self.leveling.push(sample);
                let sample = self.sibilance.push(sample);
                self.clarity.push(sample)
            })
            .collect()
    }
}

fn validate<T: Copy + Into<f64>>(samples: &[T]) -> Result<()> {
    if samples.is_empty() {
        return Err(DspError::new("Voice chain input contains no samples."));
    }
    if !samples.iter().all(|&x| x.into().is_finite()) {
        return Err(DspError::new(
            "Voice chain input contains NaN or infinite values.",
        ));
    }
    Ok(())
}
