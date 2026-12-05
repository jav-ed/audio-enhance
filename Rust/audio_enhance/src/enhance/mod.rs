//! `audio-enhance FILE`, `audio-enhance audio|video INPUT`: plan every output first, so
//! a collision or unsupported file fails before minutes of processing, then enhance
//! file by file. A source is deleted only after its output is finalized.

mod pipeline;

use std::path::{Path, PathBuf};
use std::time::Instant;

use voice_dsp::denoise::Model;
use voice_dsp::voice_chain::DELIVERY_LUFS;
use voice_dsp::wav::{fit_headroom, read_mono};

use crate::cli::EnhanceArgs;
use crate::error::{Error, Result};
use crate::media::discovery::{absolute, detect_kind, discover, output_dir, require_free_outputs};
use crate::media::video::{self, VideoContext};
use crate::media::{wav, Kind};
use pipeline::{Pipeline, DENOISE_RATE};

pub fn run(kind: Option<Kind>, arguments: EnhanceArgs) -> Result<()> {
    let input = absolute(arguments.input.as_deref().ok_or_else(|| {
        Error::new("Internal error: clap let an enhance run through without INPUT.")
    })?)?;
    let kind = match kind {
        Some(kind) => kind,
        None => detect_kind(&input)?,
    };
    let sources = discover(&input, kind)?;
    let folder = output_dir(&input, arguments.output.as_deref())?;

    // Probe every video before processing: unsupported media fails early.
    let contexts: Vec<Option<VideoContext>> = match kind {
        Kind::Audio => sources.iter().map(|_| None).collect(),
        Kind::Video => sources
            .iter()
            .map(|source| video::probe(source).map(Some))
            .collect::<Result<_>>()?,
    };
    let outputs: Vec<PathBuf> = sources
        .iter()
        .zip(&contexts)
        .map(|(source, context)| {
            let extension = context
                .as_ref()
                .map_or("wav".to_string(), VideoContext::output_extension);
            // Not with_extension: a stem like "take.v2" would lose its ".v2".
            let stem = source.file_stem().unwrap_or_default().to_string_lossy();
            folder.join(format!("{stem}.{extension}"))
        })
        .collect();
    require_free_outputs(&sources, &outputs)?;

    let model = if arguments.fast {
        Model::Dpdfnet2
    } else {
        Model::Dpdfnet8
    };
    let model_path = match arguments.denoising.denoise {
        true => Some(crate::model::path_for(model, arguments.model.as_deref())?),
        false => None,
    };
    let pipeline = Pipeline::new(
        model_path.as_deref().map(|path| (model, path)),
        arguments.target_lufs.unwrap_or(DELIVERY_LUFS),
    )?;

    for (index, ((source, context), output)) in
        sources.iter().zip(&contexts).zip(&outputs).enumerate()
    {
        eprintln!(
            "enhancing {}/{}: {}",
            index + 1,
            sources.len(),
            source.display()
        );
        let start = Instant::now();
        match context {
            None => enhance_wav(&pipeline, source, output)?,
            Some(context) => enhance_video(&pipeline, context, output)?,
        }
        let deleted = arguments.delete_source && delete_source(source, output)?;
        let note = if deleted { " (source deleted)" } else { "" };
        println!(
            "enhanced: {} -> {}{note} [{:.1} s]",
            source.display(),
            output.display(),
            start.elapsed().as_secs_f64()
        );
    }
    println!("completed: {} file(s)", sources.len());
    Ok(())
}

fn enhance_wav(pipeline: &Pipeline, source: &Path, output: &Path) -> Result<()> {
    let audio = read_mono(source)?;
    let enhanced = pipeline.process(&audio.samples, audio.sample_rate)?;
    wav::write_float(output, &enhanced, audio.sample_rate)
}

fn enhance_video(pipeline: &Pipeline, context: &VideoContext, output: &Path) -> Result<()> {
    // The audio is re-encoded anyway, so a denoised video's track is decoded straight
    // at DPDFNet's 48 kHz and written at 48 kHz.
    let rate = if pipeline.denoises() {
        DENOISE_RATE
    } else {
        context.sample_rate
    };
    let decoded = video::decode_audio(context, rate)?;
    let samples = fit_headroom(decoded, &context.source.display().to_string())?;
    let enhanced = pipeline.process(&samples, rate)?;
    video::write(output, context, &enhanced, rate)
}

fn delete_source(source: &Path, output: &Path) -> Result<bool> {
    std::fs::remove_file(source).map_err(|error| {
        Error::new(format!(
            "Enhanced output was written to '{}', but deleting the source '{}' failed: {error}",
            output.display(),
            source.display()
        ))
    })?;
    Ok(true)
}
