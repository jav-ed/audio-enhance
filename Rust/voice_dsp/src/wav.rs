//! WAV in and out with the Python adapter's rules (`media/audio.py`): integers map
//! to [-1, 1] by the format's largest magnitude, two channels are averaged, float
//! input above full scale is scaled down to exactly full scale, output is mono f32.

use std::path::Path;

use crate::error::{DspError, Result};

// Float above +24 dBFS is mis-encoded data, not a hot recording.
const MAX_PLAUSIBLE_FLOAT_PEAK: f32 = 16.0;

pub struct MonoAudio {
    pub samples: Vec<f32>,
    pub sample_rate: u32,
}

pub fn read_mono(path: &Path) -> Result<MonoAudio> {
    let fail = |error: hound::Error| {
        DspError::new(format!(
            "Could not read WAV file '{}': {error}",
            path.display()
        ))
    };
    let mut reader = hound::WavReader::open(path).map_err(fail)?;
    let spec = reader.spec();
    let interleaved: Vec<f32> = match spec.sample_format {
        hound::SampleFormat::Float => reader
            .samples::<f32>()
            .collect::<std::result::Result<_, _>>()
            .map_err(fail)?,
        hound::SampleFormat::Int => {
            let scale = (1i64 << (spec.bits_per_sample - 1)) as f32;
            reader
                .samples::<i32>()
                .map(|s| s.map(|v| v as f32 / scale))
                .collect::<std::result::Result<_, _>>()
                .map_err(fail)?
        }
    };
    let samples: Vec<f32> = match spec.channels {
        1 => interleaved,
        2 => interleaved
            .as_chunks::<2>()
            .0
            .iter()
            .map(|[left, right]| (left + right) / 2.0)
            .collect(),
        count => {
            return Err(DspError::new(format!(
                "Only mono and stereo inputs are supported; '{}' has {count} channels.",
                path.display()
            )))
        }
    };
    if samples.is_empty() {
        return Err(DspError::new(format!(
            "WAV file '{}' contains no samples.",
            path.display()
        )));
    }
    Ok(MonoAudio {
        samples: fit_headroom(samples, path)?,
        sample_rate: spec.sample_rate,
    })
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

fn fit_headroom(samples: Vec<f32>, path: &Path) -> Result<Vec<f32>> {
    if !samples.iter().all(|x| x.is_finite()) {
        return Err(DspError::new(format!(
            "Audio in '{}' contains NaN or infinite sample values.",
            path.display()
        )));
    }
    let peak = samples.iter().fold(0.0f32, |a, &b| a.max(b.abs()));
    if peak > MAX_PLAUSIBLE_FLOAT_PEAK {
        return Err(DspError::new(format!(
            "Float audio in '{}' peaks at {peak:.1}, above the plausible +24 dBFS for a recording. \
             The samples are likely mis-encoded (integer-scaled values stored as float).",
            path.display()
        )));
    }
    if peak <= 1.0 {
        return Ok(samples);
    }
    Ok(samples.into_iter().map(|x| x / peak).collect())
}
