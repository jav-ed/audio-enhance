//! `cargo run --release --example restore_parity -- LEVELED.wav DENOISED.wav OUTPUT.wav`
//!
//! Runs everything after the denoiser (tone match, pause reducer, chain) on a take
//! someone else denoised, so the Rust DSP can be checked against the Python render
//! on the very same denoiser output.

use std::path::Path;

use voice_dsp::restore::{pause_reducer, tone_match};
use voice_dsp::voice_chain::{apply_voice_chain, CEILING_DBTP, DELIVERY_LUFS};
use voice_dsp::wav::{read_mono, write_mono_f32, MonoAudio};
use voice_dsp::DspError;

fn main() -> Result<(), DspError> {
    let paths: Vec<String> = std::env::args().skip(1).collect();
    let [leveled, denoised, output] = paths.as_slice() else {
        return Err(DspError::new(
            "usage: restore_parity LEVELED.wav DENOISED.wav OUTPUT.wav",
        ));
    };
    let leveled = read_mono(Path::new(leveled))?;
    let denoised = read_mono(Path::new(denoised))?;
    let rate = leveled.sample_rate as f64;
    let to_f64 = |samples: &[f32]| samples.iter().map(|&x| x as f64).collect::<Vec<f64>>();
    let matched =
        tone_match::tone_match(&to_f64(&leveled.samples), &to_f64(&denoised.samples), rate)?;
    let reduced = pause_reducer::reduce_pauses(&matched, rate, pause_reducer::DEPTH_DB)?;
    let samples = apply_voice_chain(&reduced, rate, DELIVERY_LUFS, CEILING_DBTP)?;
    write_mono_f32(
        Path::new(output),
        &MonoAudio {
            samples,
            sample_rate: leveled.sample_rate,
        },
    )
}
