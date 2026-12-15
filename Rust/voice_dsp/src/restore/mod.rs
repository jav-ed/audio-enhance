//! Restoration for denoised takes (`Project_Manag/Docs/Decisions/natural.md`):
//! 1. `tone_match`: gives the voice back what DPDFNet took from it while speaking.
//! 2. `pause_reducer`: lowers pauses after the shared 70 Hz rumble cut.

pub mod pause_reducer;
pub mod speech;
pub mod tone_match;
