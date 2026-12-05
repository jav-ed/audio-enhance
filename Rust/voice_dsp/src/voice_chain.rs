//! The voice chain (chain E). Port of `src/audio_enhancement/voice_chain.py`, which
//! holds the reason for every value; change a value there and here together.
//!
//! It runs in two parts around the denoiser:
//! 1. `level_for_processing`: one working loudness, so every threshold after it
//!    means the same for a quiet or a hot take.
//! 2. DeepFilterNet with its attenuation capped (`denoise`, optional).
//! 3. `apply_voice_chain`: tone, dynamics, delivery level.

use crate::dynamics::{compress, de_ess, Compressor};
use crate::error::{DspError, Result};
use crate::filters::{butterworth, eq, sos_filter};
use crate::{loudness, true_peak};

pub const WORKING_LUFS: f64 = -23.0;
pub const DENOISE_ATTENUATION_LIMIT_DB: f32 = 18.0;
pub const DELIVERY_LUFS: f64 = -16.0;
pub const CEILING_DBTP: f64 = -1.0;
const LIMITER_HOLD_MS: f64 = 5.0;

/// Bring the take to the working loudness. Returns f32, like the Python step, since
/// the denoiser works in f32.
pub fn level_for_processing(samples: &[f32], sample_rate: f64) -> Result<Vec<f32>> {
    validate(samples)?;
    let working: Vec<f64> = samples.iter().map(|&x| x as f64).collect();
    let leveled = loudness::normalize(&working, sample_rate, WORKING_LUFS)?;
    Ok(leveled.into_iter().map(|x| x as f32).collect())
}

/// Expects audio at WORKING_LUFS (`level_for_processing` ran, then the denoiser).
pub fn apply_voice_chain(
    samples: &[f32],
    sample_rate: f64,
    target_lufs: f64,
    ceiling_dbtp: f64,
) -> Result<Vec<f32>> {
    validate(samples)?;
    // Each stage replaces `working`, so the previous buffer is freed at once; with
    // shadowing, a 10-minute take held every stage's copy (2.9 GB).
    let mut working: Vec<f64> = samples.iter().map(|&x| x as f64).collect();

    // Rumble only: 2nd-order Butterworth at 70 Hz keeps the chest of the voice.
    working = sos_filter(&butterworth::high_pass(2, 70.0, sample_rate)?, &working);
    // Corrective EQ before dynamics: 160-300 Hz was the loudest, boomy band.
    working = eq::peaking(&working, sample_rate, 260.0, -3.0, 1.1)?;
    // Gentle leveling; the threshold assumes the working loudness above.
    let leveling = Compressor {
        threshold_db: -24.0,
        ratio: 2.5,
        knee_width_db: 10.0,
        attack_ms: 12.0,
        release_ms: 120.0,
    };
    working = compress(&working, sample_rate, leveling)?;
    // De-ess after compression and before any treble boost.
    working = de_ess(&working, sample_rate, 4500.0, 8500.0, -36.0, 4.0)?;
    // Clarity and air.
    working = eq::peaking(&working, sample_rate, 3200.0, 2.5, 0.8)?;
    working = eq::high_shelf(&working, sample_rate, 10000.0, 2.0, 1.0)?;
    // Deliver: loudness target first, then the true-peak ceiling.
    working = loudness::normalize(&working, sample_rate, target_lufs)?;
    working = true_peak::limit(&working, sample_rate, ceiling_dbtp, LIMITER_HOLD_MS)?;
    Ok(working.into_iter().map(|x| x as f32).collect())
}

fn validate(samples: &[f32]) -> Result<()> {
    if samples.is_empty() {
        return Err(DspError::new("Voice chain input contains no samples."));
    }
    if !samples.iter().all(|x| x.is_finite()) {
        return Err(DspError::new(
            "Voice chain input contains NaN or infinite values.",
        ));
    }
    Ok(())
}
