//! Video: probe the streams, decode the first audio stream to mono f32, and remux the
//! enhanced audio with the video stream copied untouched.

use std::path::{Path, PathBuf};

use serde_json::Value;
use voice_dsp::wav::mix_to_mono;

use super::discovery::extension;
use super::tools::{finalize, require_command, run, run_json, temporary_beside};
use crate::error::{Error, Result};

pub struct VideoContext {
    pub source: PathBuf,
    pub audio_codec: String,
    pub sample_rate: u32,
    pub channels: usize,
    variable_frame_rate: bool,
    // The enhanced track is encoded at this rate: the source's own quality, never more
    // (a bigger file without a better sound) and never less.
    audio_bit_rate: u64,
}

impl VideoContext {
    /// VFR input goes to MKV; CFR keeps its container.
    pub fn output_extension(&self) -> String {
        if self.variable_frame_rate {
            "mkv".to_string()
        } else {
            extension(&self.source)
        }
    }
}

pub fn probe(path: &Path) -> Result<VideoContext> {
    require_command("ffprobe")?;
    require_command("mediainfo")?;
    let shown = path.display();
    let probe = run_json(
        &strings(
            &[
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=codec_type,codec_name,sample_rate,channels,bit_rate",
                "-of",
                "json",
            ],
            path,
        ),
        &format!("probing streams in '{shown}'"),
    )?;
    let streams = probe["streams"]
        .as_array()
        .ok_or_else(|| Error::new(format!("ffprobe returned no stream list for '{shown}'.")))?;
    let first = |kind: &str| streams.iter().find(|stream| stream["codec_type"] == kind);
    first("video").ok_or_else(|| Error::new(format!("No video stream found in '{shown}'.")))?;
    let audio =
        first("audio").ok_or_else(|| Error::new(format!("No audio stream found in '{shown}'.")))?;

    let audio_codec = audio["codec_name"]
        .as_str()
        .filter(|codec| !codec.is_empty())
        .ok_or_else(|| {
            Error::new(format!(
                "Audio codec is missing from ffprobe output for '{shown}'."
            ))
        })?
        .to_string();
    let sample_rate: u32 = audio["sample_rate"]
        .as_str()
        .and_then(|value| value.parse().ok())
        .filter(|&rate| rate > 0)
        .ok_or_else(|| {
            Error::new(format!(
                "Audio sample rate is missing or malformed for '{shown}': {}.",
                audio["sample_rate"]
            ))
        })?;
    let channels = audio["channels"]
        .as_u64()
        .filter(|&count| count > 0)
        .ok_or_else(|| {
            Error::new(format!(
                "Audio channel count is missing or malformed for '{shown}': {}.",
                audio["channels"]
            ))
        })? as usize;
    Ok(VideoContext {
        source: path.to_path_buf(),
        audio_codec,
        sample_rate,
        channels,
        variable_frame_rate: variable_frame_rate(path)?,
        audio_bit_rate: audio_bit_rate(path, &audio["bit_rate"])?,
    })
}

/// Decode the first audio stream at `sample_rate`, mixed to mono at its decoded level
/// (hot AAC may exceed 1.0).
pub fn decode_audio(context: &VideoContext, sample_rate: u32) -> Result<Vec<f32>> {
    require_command("ffmpeg")?;
    let shown = context.source.display();
    // No -ac: FFmpeg's own channel conversion is not level-preserving (stereo to mono
    // +3 dB); decode the native layout and average in mix_to_mono.
    let mut arguments = strings(&["ffmpeg", "-v", "error", "-i"], &context.source);
    arguments.extend(["-map", "0:a:0", "-f", "f32le", "-ar"].map(String::from));
    arguments.extend([sample_rate.to_string(), "pipe:1".to_string()]);
    let bytes = run(
        &arguments,
        None,
        &format!("extracting audio from '{shown}'"),
    )?;
    if bytes.is_empty() || !bytes.len().is_multiple_of(4) {
        return Err(Error::new(format!(
            "FFmpeg returned {} bytes of float32 audio for '{shown}'; expected a non-empty multiple of 4.",
            bytes.len()
        )));
    }
    let interleaved: Vec<f32> = bytes
        .as_chunks::<4>()
        .0
        .iter()
        .map(|chunk| f32::from_le_bytes(*chunk))
        .collect();
    Ok(mix_to_mono(
        &interleaved,
        context.channels,
        &shown.to_string(),
    )?)
}

pub fn write(path: &Path, context: &VideoContext, samples: &[f32], sample_rate: u32) -> Result<()> {
    require_command("ffmpeg")?;
    if extension(path) != context.output_extension() {
        return Err(Error::new(format!(
            "Internal error: video output '{}' must end in .{}.",
            path.display(),
            context.output_extension()
        )));
    }
    let temporary = temporary_beside(path)?;
    let temporary_name = temporary.with_extension(context.output_extension());
    let mut arguments = strings(&["ffmpeg", "-v", "error", "-i"], &context.source);
    arguments.extend(
        [
            "-f",
            "f32le",
            "-ar",
            &sample_rate.to_string(),
            "-ac",
            "1",
            "-i",
            "pipe:0",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "0",
            "-c:v",
            "copy",
            "-c:a",
            &context.audio_codec,
            // The source's own rate. FFmpeg's AAC default for mono is about 70 kbps: it
            // dulls the voice and its overshoot lifted a -1.0 dBTP output to -0.25 dBTP.
            "-b:a",
            &context.audio_bit_rate.to_string(),
            "-ac",
            "1",
            "-channel_layout",
            "mono",
            "-metadata:s:a:0",
            "title=Enhanced Audio",
        ]
        .map(String::from),
    );
    arguments.push(temporary_name.display().to_string());
    let bytes: Vec<u8> = samples
        .iter()
        .flat_map(|sample| sample.to_le_bytes())
        .collect();
    if let Err(error) = run(
        &arguments,
        Some(&bytes),
        &format!("writing enhanced video '{}'", path.display()),
    ) {
        let _ = std::fs::remove_file(&temporary_name);
        return Err(error);
    }
    finalize(&temporary_name, path)
}

// MP4 and MOV report the stream's bit rate; MKV usually does not, so there it is
// measured: the audio packets' bytes over the stream's duration.
fn audio_bit_rate(path: &Path, reported: &Value) -> Result<u64> {
    let shown = path.display();
    if let Some(text) = reported.as_str() {
        return text.parse().map_err(|_| {
            Error::new(format!(
                "Audio bit rate is malformed for '{shown}': {text:?}."
            ))
        });
    }
    let probe = run_json(
        &strings(
            &[
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "a:0",
                "-show_entries",
                "packet=size,pts_time,duration_time",
                "-of",
                "json",
            ],
            path,
        ),
        &format!("measuring the audio bit rate of '{shown}'"),
    )?;
    let malformed = || {
        Error::new(format!(
            "ffprobe returned malformed audio packets for '{shown}'."
        ))
    };
    let packets = probe["packets"]
        .as_array()
        .filter(|list| !list.is_empty())
        .ok_or_else(|| {
            Error::new(format!(
                "ffprobe found no audio packets to measure the bit rate of '{shown}'."
            ))
        })?;
    let number = |packet: &Value, key: &str| -> Result<f64> {
        packet[key]
            .as_str()
            .and_then(|text| text.parse().ok())
            .ok_or_else(malformed)
    };
    let mut total_bytes = 0.0;
    for packet in packets {
        total_bytes += number(packet, "size")?;
    }
    let last = &packets[packets.len() - 1];
    let start = number(&packets[0], "pts_time")?;
    let end = number(last, "pts_time")? + number(last, "duration_time")?;
    if end <= start {
        return Err(Error::new(format!(
            "Audio stream of '{shown}' has no duration to measure a bit rate over."
        )));
    }
    Ok((total_bytes * 8.0 / (end - start)).round() as u64)
}

fn variable_frame_rate(path: &Path) -> Result<bool> {
    let shown = path.display();
    let metadata = run_json(
        &strings(&["mediainfo", "--Output=JSON"], path),
        &format!("reading the frame-rate mode of '{shown}'"),
    )?;
    let tracks = metadata["media"]["track"]
        .as_array()
        .ok_or_else(|| Error::new(format!("MediaInfo returned no track list for '{shown}'.")))?;
    let video = tracks
        .iter()
        .find(|track| track["@type"] == "Video")
        .ok_or_else(|| Error::new(format!("MediaInfo returned no video track for '{shown}'.")))?;
    match video["FrameRate_Mode"].as_str() {
        Some("VFR") => Ok(true),
        Some("CFR") => Ok(false),
        other => Err(Error::new(format!(
            "Unsupported or missing frame-rate mode for '{shown}': {other:?}. Expected MediaInfo \
             to report CFR or VFR."
        ))),
    }
}

fn strings(parts: &[&str], path: &Path) -> Vec<String> {
    let mut arguments: Vec<String> = parts.iter().map(|part| part.to_string()).collect();
    arguments.push(path.display().to_string());
    arguments
}
