//! The voice chain on one mono take: level, then optionally DPDFNet with tone match
//! then the Natural voice chain. The order and every value
//! are the `voice_dsp` library's; see its `lib.rs`.

use voice_dsp::denoise::{segments_for, Denoiser, Model, WARM_UP_SECONDS};
use voice_dsp::restore::tone_match;
use voice_dsp::voice_chain::{self, CEILING_DBTP, DENOISE_ATTENUATION_LIMIT_DB};

use crate::error::{Error, Result};

/// DPDFNet runs at 48 kHz only.
pub const DENOISE_RATE: u32 = 48_000;

pub struct Pipeline {
    denoiser: Option<Denoiser>,
    target_lufs: f64,
}

impl Pipeline {
    /// Loads and checks the model once for the whole batch.
    pub fn new(model: Option<(Model, &std::path::Path)>, target_lufs: f64) -> Result<Self> {
        let denoiser = match model {
            Some((model, path)) => Some(Denoiser::new(model, path, DENOISE_ATTENUATION_LIMIT_DB)?),
            None => None,
        };
        Ok(Self {
            denoiser,
            target_lufs,
        })
    }

    pub fn denoises(&self) -> bool {
        self.denoiser.is_some()
    }

    pub fn process(&self, samples: &[f32], sample_rate: u32) -> Result<Vec<f32>> {
        let rate = sample_rate as f64;
        let leveled = voice_chain::level_for_processing(samples, rate)?;
        let mut working: Vec<f64> = leveled.iter().map(|&x| x as f64).collect();
        if let Some(denoiser) = &self.denoiser {
            if sample_rate != DENOISE_RATE {
                return Err(Error::new(format!(
                    "--denoise needs 48 kHz audio, this take is {sample_rate} Hz. Convert it first, \
                     e.g. `ffmpeg -i in.wav -ar 48000 -c:a pcm_f32le in_48k.wav`, or use --no-denoise."
                )));
            }
            let denoised = denoiser.process_parallel(
                &leveled,
                sample_rate,
                segments_for(leveled.len()),
                WARM_UP_SECONDS,
            )?;
            let denoised: Vec<f64> = denoised.into_iter().map(|x| x as f64).collect();
            // DPDFNet dulls the voice above 600 Hz; tone match gives the take its own
            // spectrum back before rumble and pause processing.
            working = tone_match::tone_match(&working, &denoised, rate)?;
        }
        Ok(voice_chain::apply_voice_chain(
            working,
            self.denoises(),
            rate,
            self.target_lufs,
            CEILING_DBTP,
        )?)
    }
}
