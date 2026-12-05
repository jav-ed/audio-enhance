//! Stages that run right after the denoiser (decided 2026-12-05, see
//! `Project_Manag/Docs/Decisions/noise_Model.md`):
//! 1. `tone_match`: gives the voice back what DPDFNet took from it while speaking.
//! 2. `pause_reducer`: lowers the pauses, leaving words and breaths alone.

pub mod pause_reducer;
pub mod speech;
pub mod tone_match;
