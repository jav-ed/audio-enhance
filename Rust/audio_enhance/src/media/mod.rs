//! Media in and out: which files a run takes, WAV and video decoding to mono f32,
//! and writing outputs atomically so a failed run never leaves a complete-looking file.

pub mod discovery;
pub mod signal;
pub mod tools;
pub mod video;
pub mod wav;

pub use discovery::Kind;

pub const AUDIO_EXTENSIONS: [&str; 1] = ["wav"];
pub const VIDEO_EXTENSIONS: [&str; 6] = ["avi", "flv", "mkv", "mov", "mp4", "wmv"];
