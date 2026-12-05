//! The voice chain of `audio-enhance` (chain E, the default since 2026-12-05) as a
//! dependency-light Rust library, so other projects (an Android app through JNI, a
//! Python CLI through bindings) can reuse it.
//!
//! Every stage is a port of the Python stage of the same name in
//! `src/audio_enhancement/` and must give the same numbers; `voice_chain.rs` holds
//! the order and the values. All processing is mono `f64`, like the Python chain.

pub mod dynamics;
pub mod error;
pub mod filters;
pub mod loudness;
pub mod true_peak;
pub mod voice_chain;
pub mod wav;

#[cfg(feature = "denoise")]
pub mod denoise;

pub use error::DspError;
