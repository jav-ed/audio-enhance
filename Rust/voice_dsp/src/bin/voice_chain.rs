//! `voice-chain INPUT.wav OUTPUT.wav [--denoise] [--target-lufs LUFS]`
//!
//! Runs the voice chain on one WAV file and prints each step's time as JSON to
//! stderr, for comparing against the Python chain (quality and speed).

use std::path::PathBuf;
use std::process::ExitCode;
use std::time::Instant;

use voice_dsp::voice_chain::{self, CEILING_DBTP, DELIVERY_LUFS};
use voice_dsp::wav::{self, MonoAudio};
use voice_dsp::DspError;

const USAGE: &str = "usage: voice-chain INPUT.wav OUTPUT.wav [--denoise] [--target-lufs LUFS]";

struct Arguments {
    input: PathBuf,
    output: PathBuf,
    denoise: bool,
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
    let mut samples = voice_chain::level_for_processing(&audio.samples, rate)?;
    timed("level", start);

    if arguments.denoise {
        samples = denoise(&samples, audio.sample_rate as usize, &mut timed)?;
    }

    let start = Instant::now();
    let samples =
        voice_chain::apply_voice_chain(&samples, rate, arguments.target_lufs, CEILING_DBTP)?;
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
    sample_rate: usize,
    timed: &mut impl FnMut(&'static str, Instant),
) -> Result<Vec<f32>, DspError> {
    let start = Instant::now();
    let denoiser = voice_dsp::denoise::Denoiser::new(voice_chain::DENOISE_ATTENUATION_LIMIT_DB)?;
    timed("model_load", start);
    let start = Instant::now();
    let cores = std::thread::available_parallelism().map_or(1, |count| count.get());
    let denoised = match std::env::var("VOICE_CHAIN_STREAM") {
        // Benchmark switch: the single-stream path an app would use.
        Ok(_) => denoiser.process(samples, sample_rate)?,
        Err(_) => denoiser.process_parallel(samples, sample_rate, cores)?,
    };
    timed("denoise", start);
    Ok(denoised)
}

#[cfg(not(feature = "denoise"))]
fn denoise(
    _: &[f32],
    _: usize,
    _: &mut impl FnMut(&'static str, Instant),
) -> Result<Vec<f32>, DspError> {
    Err(DspError::new(
        "--denoise needs the `denoise` feature; rebuild without --no-default-features.",
    ))
}

fn parse(raw: Vec<String>) -> Result<Arguments, DspError> {
    let mut positional = Vec::new();
    let (mut denoise, mut target_lufs) = (false, DELIVERY_LUFS);
    let mut iterator = raw.into_iter();
    while let Some(argument) = iterator.next() {
        match argument.as_str() {
            "--denoise" => denoise = true,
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
    Ok(Arguments {
        input,
        output,
        denoise,
        target_lufs,
    })
}
