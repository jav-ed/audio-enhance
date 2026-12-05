//! `voice-chain INPUT.wav OUTPUT.wav [--denoise --model MODEL.onnx] [--target-lufs LUFS]`
//!
//! Runs the voice chain on one WAV file and prints each step's time as JSON to
//! stderr, for comparing against the Python renders (quality and speed). With
//! `--denoise`, DPDFNet-8 runs, then tone match and the pause reducer.

use std::path::PathBuf;
use std::process::ExitCode;
use std::time::Instant;

use voice_dsp::voice_chain::{self, CEILING_DBTP, DELIVERY_LUFS};
use voice_dsp::wav::{self, MonoAudio};
use voice_dsp::{restore, DspError};

const USAGE: &str =
    "usage: voice-chain INPUT.wav OUTPUT.wav [--denoise --model MODEL.onnx] [--target-lufs LUFS]";

struct Arguments {
    input: PathBuf,
    output: PathBuf,
    // Some(model) when denoising.
    model: Option<PathBuf>,
    target_lufs: f64,
}

fn main() -> ExitCode {
    match run() {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("Error: {error}");
            ExitCode::FAILURE
        }
    }
}

fn run() -> Result<(), DspError> {
    let arguments = parse(std::env::args().skip(1).collect())?;
    let mut timings: Vec<(&str, f64)> = Vec::new();
    let mut timed = |label, start: Instant| timings.push((label, start.elapsed().as_secs_f64()));

    let start = Instant::now();
    let audio = wav::read_mono(&arguments.input)?;
    timed("read", start);
    let rate = audio.sample_rate as f64;

    let start = Instant::now();
    let leveled = voice_chain::level_for_processing(&audio.samples, rate)?;
    timed("level", start);
    let mut working: Vec<f64> = leveled.iter().map(|&x| x as f64).collect();

    if let Some(model) = &arguments.model {
        let denoised = denoise(&leveled, audio.sample_rate, model, &mut timed)?;
        let start = Instant::now();
        let denoised: Vec<f64> = denoised.into_iter().map(|x| x as f64).collect();
        working = restore::tone_match::tone_match(&working, &denoised, rate)?;
        working = restore::pause_reducer::reduce_pauses(
            &working,
            rate,
            restore::pause_reducer::DEPTH_DB,
        )?;
        timed("restore", start);
    }

    let start = Instant::now();
    let samples =
        voice_chain::apply_voice_chain(&working, rate, arguments.target_lufs, CEILING_DBTP)?;
    timed("chain", start);

    let start = Instant::now();
    wav::write_mono_f32(
        &arguments.output,
        &MonoAudio {
            samples,
            sample_rate: audio.sample_rate,
        },
    )?;
    timed("write", start);

    let fields: Vec<String> = timings
        .iter()
        .map(|(label, seconds)| format!("\"{label}\": {seconds:.3}"))
        .collect();
    eprintln!("{{{}}}", fields.join(", "));
    Ok(())
}

#[cfg(feature = "denoise")]
fn denoise(
    samples: &[f32],
    sample_rate: u32,
    model: &std::path::Path,
    timed: &mut impl FnMut(&'static str, Instant),
) -> Result<Vec<f32>, DspError> {
    let start = Instant::now();
    let denoiser = voice_dsp::denoise::Denoiser::new(
        voice_dsp::denoise::Model::Dpdfnet8,
        model,
        voice_chain::DENOISE_ATTENUATION_LIMIT_DB,
    )?;
    timed("model_load", start);
    let start = Instant::now();
    // Benchmark switches: VOICE_CHAIN_STREAM for the single stream an app would use,
    // VOICE_CHAIN_SEGMENTS and VOICE_CHAIN_WARM_UP to measure the parallel joins.
    let number = |name: &str, default: f64| -> Result<f64, DspError> {
        std::env::var(name).map_or(Ok(default), |value| {
            value
                .parse()
                .map_err(|_| DspError::new(format!("{name} is not a number: '{value}'.")))
        })
    };
    let denoised = match std::env::var("VOICE_CHAIN_STREAM") {
        Ok(_) => denoiser.process(samples, sample_rate)?,
        Err(_) => denoiser.process_parallel(
            samples,
            sample_rate,
            number(
                "VOICE_CHAIN_SEGMENTS",
                voice_dsp::denoise::segments_for(samples.len()) as f64,
            )? as usize,
            number("VOICE_CHAIN_WARM_UP", voice_dsp::denoise::WARM_UP_SECONDS)?,
        )?,
    };
    timed("denoise", start);
    Ok(denoised)
}

#[cfg(not(feature = "denoise"))]
fn denoise(
    _: &[f32],
    _: u32,
    _: &std::path::Path,
    _: &mut impl FnMut(&'static str, Instant),
) -> Result<Vec<f32>, DspError> {
    Err(DspError::new(
        "--denoise needs the `denoise` feature; rebuild without --no-default-features.",
    ))
}

fn parse(raw: Vec<String>) -> Result<Arguments, DspError> {
    let mut positional = Vec::new();
    let (mut denoise, mut model, mut target_lufs) = (false, None, DELIVERY_LUFS);
    let mut iterator = raw.into_iter();
    while let Some(argument) = iterator.next() {
        match argument.as_str() {
            "--denoise" => denoise = true,
            "--model" => {
                let value = iterator
                    .next()
                    .ok_or_else(|| DspError::new(format!("--model needs a path. {USAGE}")))?;
                model = Some(PathBuf::from(value));
            }
            "--target-lufs" => {
                let value = iterator.next().ok_or_else(|| {
                    DspError::new(format!("--target-lufs needs a value. {USAGE}"))
                })?;
                target_lufs = value.parse().map_err(|_| {
                    DspError::new(format!("--target-lufs is not a number: '{value}'."))
                })?;
            }
            flag if flag.starts_with("--") => {
                return Err(DspError::new(format!("Unknown option '{flag}'. {USAGE}")))
            }
            _ => positional.push(PathBuf::from(argument)),
        }
    }
    let [input, output]: [PathBuf; 2] = positional
        .try_into()
        .map_err(|_| DspError::new(format!("Expected an input and an output WAV. {USAGE}")))?;
    let model = match (denoise, model) {
        (true, Some(model)) => Some(model),
        (false, None) => None,
        (true, None) => {
            return Err(DspError::new(format!(
                "--denoise needs --model MODEL.onnx. {USAGE}"
            )))
        }
        (false, Some(_)) => {
            return Err(DspError::new(format!(
                "--model only applies with --denoise. {USAGE}"
            )))
        }
    };
    Ok(Arguments {
        input,
        output,
        model,
        target_lufs,
    })
}
