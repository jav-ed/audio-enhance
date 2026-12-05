//! DPDFNet (Ceva, Apache-2.0) through `hushmic-denoiser` on ONNX Runtime: DPDFNet-8
//! (`dpdfnet8_48khz_hr`), chosen over DeepFilterNet 3 by listening on 2026-12-05, or the
//! 3 times faster DPDFNet-2. On its own it dulls the voice, so `restore::tone_match`
//! must run after it. See
//! `Project_Manag/Docs/Decisions/noise_Model.md`.

use std::path::{Path, PathBuf};

use hushmic_denoiser::{Denoiser as Engine, HOP, SAMPLE_RATE};
use sha2::{Digest, Sha256};

use crate::error::{DspError, Result};

/// The two 48 kHz DPDFNet models. Each is pinned by the SHA-256 of the file in Ceva's
/// Hugging Face repository at commit `dd6818d0` (the same files the `dpdfnet` 0.6.0
/// package and HushMic ship); any other file fails hard.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Model {
    /// The default, chosen by listening on 2026-12-05.
    Dpdfnet8,
    /// About 3 times faster, removes a little less noise; the CLI's `--fast`.
    Dpdfnet2,
}

impl Model {
    pub fn file_name(self) -> &'static str {
        match self {
            Model::Dpdfnet8 => "dpdfnet8_48khz_hr.onnx",
            Model::Dpdfnet2 => "dpdfnet2_48khz_hr.onnx",
        }
    }

    pub fn sha256(self) -> &'static str {
        match self {
            Model::Dpdfnet8 => "7b3afbb260a08fe9af3d16e3bda992971be1e7e951d1dee7c2d235f5c43f5631",
            Model::Dpdfnet2 => "7f0575a5cec0ba4ffd8f8bd657e06d007e4ccdd955d76faab922b9d3291dc14b",
        }
    }

    /// Where install.sh downloads the file from.
    pub fn url(self) -> String {
        format!(
            "https://huggingface.co/Ceva-IP/DPDFNet/resolve/dd6818d00f50c836fed43a6243ebe49116de5964/onnx/{}",
            self.file_name()
        )
    }
}

/// Warm-up before each parallel segment. DPDFNet-8 remembers long (it was fine-tuned on
/// 30 to 40 s segments). Measured 2026-12-05 against the single stream, worst 10 ms /
/// whole file: 10 s -9.0 / -34.8 dB, 20 s -15.5 / -45.3 dB, 29 s -31.0 / -58.5 dB.
pub const WARM_UP_SECONDS: f64 = 30.0;

/// How many parallel segments to use for a take. On the 15 W laptop, 10 minutes took
/// 185 to 203 s with 2, 4, 6 or 12 segments alike (2026-12-05): the workers share one
/// memory bus and power budget, so more segments only add warm-up work. A take shorter
/// than two warm-ups gains nothing from splitting and runs as one stream.
pub fn segments_for(samples: usize) -> usize {
    let seconds = samples as f64 / SAMPLE_RATE as f64;
    if seconds < 4.0 * WARM_UP_SECONDS {
        1
    } else {
        2
    }
}
// Real audio after a segment's end: the model answers 50 ms late, and zeros there
// would change the segment's last frames.
const LEAD_OUT_SECONDS: f64 = 0.5;

pub struct Denoiser {
    model_path: PathBuf,
    attenuation_limit_db: f32,
}

impl Denoiser {
    /// Checks the model file's checksum and that ONNX Runtime can load it.
    pub fn new(model: Model, model_path: &Path, attenuation_limit_db: f32) -> Result<Self> {
        if !(attenuation_limit_db > 0.0 && attenuation_limit_db.is_finite()) {
            return Err(DspError::new(format!(
                "DPDFNet attenuation limit must be a positive number of dB, got {attenuation_limit_db}."
            )));
        }
        verify_model(model, model_path)?;
        let denoiser = Self {
            model_path: model_path.to_path_buf(),
            attenuation_limit_db,
        };
        denoiser.engine()?;
        Ok(denoiser)
    }

    /// Denoise a whole take in one stream, the way an app would feed it live. The
    /// output has the same length and timing as the input.
    pub fn process(&self, samples: &[f32], sample_rate: u32) -> Result<Vec<f32>> {
        check_rate(sample_rate)?;
        run_stream(&mut self.engine()?, samples)
    }

    /// Denoise a whole take on several cores. Each segment starts `warm_up_seconds`
    /// early, so the model's recurrent state has settled before the part that is
    /// kept; the warm-up output is dropped.
    pub fn process_parallel(
        &self,
        samples: &[f32],
        sample_rate: u32,
        segments: usize,
        warm_up_seconds: f64,
    ) -> Result<Vec<f32>> {
        check_rate(sample_rate)?;
        if segments == 0 {
            return Err(DspError::new("DPDFNet needs at least one segment."));
        }
        let warm_up = (warm_up_seconds * SAMPLE_RATE as f64) as usize;
        let lead_out = (LEAD_OUT_SECONDS * SAMPLE_RATE as f64) as usize;
        let segment_length = samples.len().div_ceil(segments).max(1);
        let bounds: Vec<(usize, usize)> = (0..samples.len())
            .step_by(segment_length)
            .map(|start| (start, (start + segment_length).min(samples.len())))
            .collect();

        let results: Vec<Result<Vec<f32>>> = std::thread::scope(|scope| {
            let workers: Vec<_> = bounds
                .iter()
                .map(|&(start, end)| {
                    let lead_in = start.min(warm_up);
                    let tail = (end + lead_out).min(samples.len());
                    // One ONNX session per worker: each runs single-threaded.
                    scope.spawn(move || {
                        let output =
                            run_stream(&mut self.engine()?, &samples[start - lead_in..tail])?;
                        Ok(output[lead_in..lead_in + (end - start)].to_vec())
                    })
                })
                .collect();
            workers
                .into_iter()
                .map(|worker| {
                    worker
                        .join()
                        .unwrap_or_else(|_| Err(DspError::new("A DPDFNet worker thread panicked.")))
                })
                .collect()
        });
        let mut output = Vec::with_capacity(samples.len());
        for result in results {
            output.extend(result?);
        }
        Ok(output)
    }

    fn engine(&self) -> Result<Engine> {
        let mut engine = Engine::from_file(&self.model_path).map_err(|error| {
            DspError::new(format!(
                "Could not load the DPDFNet model {}: {error}",
                self.model_path.display()
            ))
        })?;
        engine.set_attenuation_limit_db(self.attenuation_limit_db);
        Ok(engine)
    }
}

fn verify_model(model: Model, path: &Path) -> Result<()> {
    let bytes = std::fs::read(path).map_err(|error| {
        DspError::new(format!(
            "Cannot read the DPDFNet model {}: {error}. Expected {} from {} \
             (Rust/audio_enhance/install.sh installs it).",
            path.display(),
            model.file_name(),
            model.url()
        ))
    })?;
    let digest: String = Sha256::digest(&bytes)
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect();
    if digest != model.sha256() {
        return Err(DspError::new(format!(
            "{} is not the approved {}: SHA-256 {digest}, expected {}.",
            path.display(),
            model.file_name(),
            model.sha256()
        )));
    }
    Ok(())
}

fn check_rate(sample_rate: u32) -> Result<()> {
    if sample_rate != SAMPLE_RATE {
        return Err(DspError::new(format!(
            "DPDFNet needs {SAMPLE_RATE} Hz audio, got {sample_rate} Hz. Resample before denoising."
        )));
    }
    Ok(())
}

fn run_stream(engine: &mut Engine, samples: &[f32]) -> Result<Vec<f32>> {
    // The model answers late by its STFT framing and group delay; feed that many
    // extra zeros, then drop the same number from the start.
    let delay = engine.latency_samples();
    let padded_length = (samples.len() + delay).div_ceil(HOP) * HOP;
    let mut input = vec![0.0f32; padded_length];
    input[..samples.len()].copy_from_slice(samples);
    let mut output = vec![0.0f32; padded_length];
    // padded_length is a multiple of HOP, so as_chunks leaves no remainder.
    for (hop_in, hop_out) in input
        .as_chunks::<HOP>()
        .0
        .iter()
        .zip(output.as_chunks_mut::<HOP>().0)
    {
        engine
            .process_hop(hop_in, hop_out)
            .map_err(|error| DspError::new(format!("DPDFNet inference failed: {error}")))?;
    }
    Ok(output[delay..delay + samples.len()].to_vec())
}
