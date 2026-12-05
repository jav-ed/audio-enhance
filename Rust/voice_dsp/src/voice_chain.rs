//! The voice chain: chain E, chosen by listening on 2026-12-05, without its mud cut
//! (dropped the same day: on the gain-0 reference take it deepened a natural dip at
//! 250 Hz and took warmth).
//!
//! It runs around the denoiser:
//! 1. `level_for_processing`: one working loudness, so every threshold after it
//!    means the same for a quiet or a hot take.
//! 2. DPDFNet-8 (or the faster DPDFNet-2) with its attenuation capped (`denoise`),
//!    then `restore`.
//! 3. `apply_voice_chain`: tone, dynamics, delivery level.

use crate::dynamics::{compress, de_ess, Compressor};
use crate::error::{DspError, Result};
use crate::filters::{butterworth, eq, sos_filter};
use crate::{loudness, true_peak};

pub const WORKING_LUFS: f64 = -23.0;
// A full-strength denoise sounded "watery" in prior art (CrispVoice); 18 dB still drops
// the pauses well down while leaving word endings and breaths intact.
pub const DENOISE_ATTENUATION_LIMIT_DB: f32 = 18.0;
// -16 LUFS mono: Apple Podcasts' target, and about -13 LUFS once a platform plays it on
// two speakers, at or above YouTube's -14. See Voice_Workflow/gain_Levels.md and goal.md.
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

/// Expects audio at WORKING_LUFS (`level_for_processing` ran, then the denoiser and
/// `restore`).
pub fn apply_voice_chain(
    samples: &[f64],
    sample_rate: f64,
    target_lufs: f64,
    ceiling_dbtp: f64,
) -> Result<Vec<f32>> {
    validate(samples)?;
    // Each stage replaces `working`, so the previous buffer is freed at once; with
    // shadowing, a 10-minute take held every stage's copy (2.9 GB).
    let mut working: Vec<f64> = samples.to_vec();

    // Every value traces back to a measured problem in our recordings, see
    // Project_Manag/Docs/Investigation/Voice_Workflow/ (diagnosis.md, options.md, results.md).
    // Rumble only: a gentle 2nd-order Butterworth at 70 Hz (-2 dB at 80 Hz, flat by
    // 150 Hz) keeps the chest of the voice.
    working = sos_filter(&butterworth::high_pass(2, 70.0, sample_rate)?, &working);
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
    // Clarity and air: presence sat about 27 dB under the low-mids in the source.
    working = eq::peaking(&working, sample_rate, 3200.0, 2.5, 0.8)?;
    working = eq::high_shelf(&working, sample_rate, 10000.0, 2.0, 1.0)?;
    // Deliver: loudness target first, then the true-peak ceiling, since a LUFS gain has
    // no peak guarantee of its own.
    working = loudness::normalize(&working, sample_rate, target_lufs)?;
    working = true_peak::limit(&working, sample_rate, ceiling_dbtp, LIMITER_HOLD_MS)?;
    Ok(working.into_iter().map(|x| x as f32).collect())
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
