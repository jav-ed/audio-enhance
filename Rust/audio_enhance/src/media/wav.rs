//! WAV outputs: the enhanced master (mono 32-bit float) and the listening copies of a
//! comparison (16-bit PCM, which every browser plays). Both are written atomically.

use std::path::Path;

use super::tools::{finalize, temporary_beside};
use crate::error::{Error, Result};

pub fn write_float(path: &Path, samples: &[f32], sample_rate: u32) -> Result<()> {
    let spec = hound::WavSpec {
        channels: 1,
        sample_rate,
        bits_per_sample: 32,
        sample_format: hound::SampleFormat::Float,
    };
    write(path, spec, samples.iter().copied())
}

pub fn write_pcm16(path: &Path, samples: &[f64], sample_rate: u32) -> Result<()> {
    let peak = samples.iter().fold(0.0f64, |a, &b| a.max(b.abs()));
    if peak > 1.0 {
        return Err(Error::new(format!(
            "Listening copy '{}' would clip (peak {peak:.3}); the matched level is wrong.",
            path.display()
        )));
    }
    let spec = hound::WavSpec {
        channels: 1,
        sample_rate,
        bits_per_sample: 16,
        sample_format: hound::SampleFormat::Int,
    };
    write(
        path,
        spec,
        samples.iter().map(|&x| (x * 32767.0).round() as i16),
    )
}

fn write<S: hound::Sample>(
    path: &Path,
    spec: hound::WavSpec,
    samples: impl Iterator<Item = S>,
) -> Result<()> {
    if path.exists() {
        return Err(Error::new(format!(
            "Refusing to overwrite existing output '{}'. Choose another output folder.",
            path.display()
        )));
    }
    let temporary = temporary_beside(path)?;
    let fail = |error: hound::Error| {
        let _ = std::fs::remove_file(&temporary);
        Error::new(format!(
            "Could not write WAV file '{}': {error}",
            path.display()
        ))
    };
    let mut writer = hound::WavWriter::create(&temporary, spec).map_err(fail)?;
    for sample in samples {
        writer.write_sample(sample).map_err(fail)?;
    }
    writer.finalize().map_err(fail)?;
    finalize(&temporary, path)
}
