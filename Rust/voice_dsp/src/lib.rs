//! The voice chain of `audio-enhance` as a Rust library, so other projects (an
//! Android app through JNI, a CLI) can reuse it. The chain was chosen by listening
//! (`Project_Manag/Docs/Decisions/natural.md`):
//!
//! 1. `voice_chain::level_for_processing`: one working loudness.
//! 2. `denoise`: DPDFNet-8, attenuation capped.
//! 3. `restore`: tone match after noise removal.
//! 4. `voice_chain::apply_voice_chain`: cut rumble, lower pauses on denoised takes,
//!    then apply dynamics, EQ and delivery levels.
//!
//! The DSP stages are ports of the Python stages of the same name in
//! `src/audio_enhancement/` of the former Python CLI (removed 2026-12-05, in git history) with the later Natural settings. All processing is mono `f64`.

pub mod denoise_plan;
pub mod dynamics;
pub mod error;
pub mod filters;
pub mod loudness;
pub mod restore;
pub mod spectral;
pub mod true_peak;
pub mod voice_chain;
pub mod wav;

#[cfg(feature = "denoise")]
pub mod denoise;

pub use error::DspError;
