//! Load a WAV or a video's audio as the mono signal the chain would see, at its stored
//! level: processing fits the headroom afterwards, analysis keeps the overs.

use std::path::Path;

use voice_dsp::wav::{read_mono_level_preserving, require_plausible_peak, MonoAudio};

use super::discovery::{extension, Kind};
use super::{video, AUDIO_EXTENSIONS, VIDEO_EXTENSIONS};
use crate::error::{Error, Result};

/// `video_rate` decodes a video at that rate (FFmpeg resamples); WAVs keep theirs.
pub fn load(path: &Path, video_rate: Option<u32>) -> Result<MonoAudio> {
    let found = extension(path);
    let kind = if AUDIO_EXTENSIONS.contains(&found.as_str()) {
        Kind::Audio
    } else if VIDEO_EXTENSIONS.contains(&found.as_str()) {
        Kind::Video
    } else {
        return Err(Error::new(format!(
            "Cannot read '{}': unsupported extension. Accepted: {}, {}.",
            path.display(),
            AUDIO_EXTENSIONS.join(", "),
            VIDEO_EXTENSIONS.join(", ")
        )));
    };
    if !path.is_file() {
        return Err(Error::new(format!(
            "Input is not an existing file: '{}'.",
            path.display()
        )));
    }
    match kind {
        Kind::Audio => Ok(read_mono_level_preserving(path)?),
        Kind::Video => {
            let context = video::probe(path)?;
            let rate = video_rate.unwrap_or(context.sample_rate);
            let samples = video::decode_audio(&context, rate)?;
            require_plausible_peak(&samples, &path.display().to_string())?;
            Ok(MonoAudio {
                samples,
                sample_rate: rate,
            })
        }
    }
}
