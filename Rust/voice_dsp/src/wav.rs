//! WAV in and out with the former Python adapter's rules (`media/audio.py`, in git history): integers map
//! to [-1, 1] by the format's largest magnitude, two channels are averaged, float
//! input above full scale is scaled down to exactly full scale, output is mono f32.

use std::io::Read;
use std::path::Path;

use crate::error::{DspError, Result};

// Float above +24 dBFS is mis-encoded data, not a hot recording.
const MAX_PLAUSIBLE_FLOAT_PEAK: f32 = 16.0;

pub struct MonoAudio {
    pub samples: Vec<f32>,
    pub sample_rate: u32,
}

/// Read for processing: float input above full scale is fitted to full scale.
pub fn read_mono(path: &Path) -> Result<MonoAudio> {
    let audio = read_mono_level_preserving(path)?;
    Ok(MonoAudio {
        samples: fit_headroom(audio.samples, &path.display().to_string())?,
        sample_rate: audio.sample_rate,
    })
}

/// Read at the stored level: a hot float WAV keeps its overs, so analysis can report
/// its real loudness and true peak.
pub fn read_mono_level_preserving(path: &Path) -> Result<MonoAudio> {
    let source = path.display().to_string();
    let mut reader = hound::WavReader::open(path).map_err(|error| read_error(&source, error))?;
    let sample_rate = reader.spec().sample_rate;
    let samples = read_mono_block(&mut reader, usize::MAX, &source)?;
    if samples.is_empty() {
        return Err(DspError::new(format!(
            "WAV file '{source}' contains no samples."
        )));
    }
    require_plausible_peak(&samples, &source)?;
    Ok(MonoAudio {
        samples,
        sample_rate,
    })
}

/// Read up to `frames` complete frames. The caller can scan the returned blocks
/// for a whole-take peak before fitting headroom.
pub fn read_mono_block<R: Read>(
    reader: &mut hound::WavReader<R>,
    frames: usize,
    source: &str,
) -> Result<Vec<f32>> {
    let spec = reader.spec();
    let count = frames.saturating_mul(usize::from(spec.channels));
    let interleaved: Vec<f32> = match spec.sample_format {
        hound::SampleFormat::Float => reader
            .samples::<f32>()
            .take(count)
            .collect::<std::result::Result<_, _>>()
            .map_err(|error| read_error(source, error))?,
        hound::SampleFormat::Int => {
            let scale = (1i64 << (spec.bits_per_sample - 1)) as f32;
            reader
                .samples::<i32>()
                .take(count)
                .map(|s| s.map(|v| v as f32 / scale))
                .collect::<std::result::Result<_, _>>()
                .map_err(|error| read_error(source, error))?
        }
    };
    mix_to_mono(&interleaved, spec.channels as usize, source)
}

fn read_error(source: &str, error: hound::Error) -> DspError {
    DspError::new(format!("Could not read WAV file '{source}': {error}"))
}

/// Average the channels: the one mixdown for WAV, video and analysis. An average keeps
/// the level of a dual-mono recording; FFmpeg's `-ac 1` would make it 3 dB hotter.
pub fn mix_to_mono(interleaved: &[f32], channels: usize, source: &str) -> Result<Vec<f32>> {
    match channels {
        1 => Ok(interleaved.to_vec()),
        2 => {
            let (frames, rest) = interleaved.as_chunks::<2>();
            if !rest.is_empty() {
                return Err(DspError::new(format!(
                    "'{source}' holds {} samples, not a whole number of stereo frames.",
                    interleaved.len()
                )));
            }
            Ok(frames
                .iter()
                .map(|[left, right]| (left + right) / 2.0)
                .collect())
        }
        count => Err(DspError::new(format!(
            "Only mono and stereo inputs are supported; '{source}' has {count} channels."
        ))),
    }
}

pub fn write_mono_f32(path: &Path, audio: &MonoAudio) -> Result<()> {
    if path.exists() {
        return Err(DspError::new(format!(
            "Refusing to overwrite existing output '{}'.",
            path.display()
        )));
    }
    let spec = hound::WavSpec {
        channels: 1,
        sample_rate: audio.sample_rate,
        bits_per_sample: 32,
        sample_format: hound::SampleFormat::Float,
    };
    let fail = |error: hound::Error| {
        DspError::new(format!(
            "Could not write WAV file '{}': {error}",
            path.display()
        ))
    };
    let mut writer = hound::WavWriter::create(path, spec).map_err(fail)?;
    for &sample in &audio.samples {
        writer.write_sample(sample).map_err(fail)?;
    }
    writer.finalize().map_err(fail)
}

/// Scale float audio that peaks above 0 dBFS down to exactly full scale. Every chain
/// re-targets the level afterwards, so this gain is not audible in the result.
pub fn fit_headroom(samples: Vec<f32>, source: &str) -> Result<Vec<f32>> {
    let peak = require_plausible_peak(&samples, source)?;
    if peak <= 1.0 {
        return Ok(samples);
    }
    Ok(samples.into_iter().map(|x| x / peak).collect())
}

/// The sample peak; fails on NaN, infinity or a peak no recording can have.
pub fn require_plausible_peak(samples: &[f32], source: &str) -> Result<f32> {
    if !samples.iter().all(|x| x.is_finite()) {
        return Err(DspError::new(format!(
            "Audio in '{source}' contains NaN or infinite sample values."
        )));
    }
    let peak = samples.iter().fold(0.0f32, |a, &b| a.max(b.abs()));
    if peak > MAX_PLAUSIBLE_FLOAT_PEAK {
        return Err(DspError::new(format!(
            "Float audio in '{source}' peaks at {peak:.1}, above the plausible +24 dBFS for a recording. \
             The samples are likely mis-encoded (integer-scaled values stored as float)."
        )));
    }
    Ok(peak)
}
