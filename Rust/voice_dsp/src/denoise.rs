//! DeepFilterNet 3 through its own Rust library (libDF with the tract ONNX runtime,
//! model embedded in the binary): the same model the Python path runs through PyTorch.

use df::tract::{DfParams, DfTract, RuntimeParams};
use ndarray::Array2;

use crate::error::{DspError, Result};

// Long enough for the model's recurrent state to forget where a segment started.
const WARM_UP_SECONDS: f64 = 10.0;
// Real audio after a segment's end: the model looks ahead, and zeros there would
// change the segment's last frames (measured -7.7 dB at a join without it).
const LEAD_OUT_SECONDS: f64 = 0.5;

pub struct Denoiser {
    model: DfTract,
    attenuation_limit_db: f32,
}

impl Denoiser {
    pub fn new(attenuation_limit_db: f32) -> Result<Self> {
        if attenuation_limit_db <= 0.0 {
            return Err(DspError::new(format!(
                "DeepFilterNet attenuation limit must be positive, got {attenuation_limit_db} dB."
            )));
        }
        // libDF skips its stages on frames it rates as pure noise or already clean.
        // Python's enhance() never skips, so the thresholds are set out of reach to
        // match the approved sound.
        let params = RuntimeParams::default_with_ch(1)
            .with_atten_lim(attenuation_limit_db)
            .with_thresholds(-100.0, 100.0, 100.0);
        let model = DfTract::new(DfParams::default(), &params).map_err(|error| {
            DspError::new(format!(
                "DeepFilterNet model initialization failed: {error}"
            ))
        })?;
        Ok(Self {
            model,
            attenuation_limit_db,
        })
    }

    pub fn sample_rate(&self) -> usize {
        self.model.sr
    }

    /// Denoise a whole take in one stream, the way an app would feed it live. The
    /// output has the same length and timing as the input.
    pub fn process(&self, samples: &[f32], sample_rate: usize) -> Result<Vec<f32>> {
        self.check_rate(sample_rate)?;
        // Every take starts from the freshly loaded state, so takes never leak into
        // each other when one Denoiser serves a whole batch.
        run_stream(&mut self.model.clone(), samples)
    }

    /// Denoise a whole take on several cores. libDF runs one 10 ms frame at a time on
    /// one core, about 6x slower than PyTorch's whole-file run on a 12-thread laptop
    /// (2026-12-05). Each segment starts WARM_UP_SECONDS early, so its recurrent
    /// state has settled before the part that is kept; the warm-up output is dropped.
    pub fn process_parallel(
        &self,
        samples: &[f32],
        sample_rate: usize,
        segments: usize,
    ) -> Result<Vec<f32>> {
        self.check_rate(sample_rate)?;
        if segments == 0 {
            return Err(DspError::new("DeepFilterNet needs at least one segment."));
        }
        let warm_up = (WARM_UP_SECONDS * sample_rate as f64) as usize;
        let lead_out = (LEAD_OUT_SECONDS * sample_rate as f64) as usize;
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
                    let limit = self.attenuation_limit_db;
                    // A tract model cannot move between threads; each worker loads its own.
                    scope.spawn(move || {
                        let mut model = Denoiser::new(limit)?.model;
                        let output = run_stream(&mut model, &samples[start - lead_in..tail])?;
                        Ok(output[lead_in..lead_in + (end - start)].to_vec())
                    })
                })
                .collect();
            workers
                .into_iter()
                .map(|worker| {
                    worker.join().unwrap_or_else(|_| {
                        Err(DspError::new("A DeepFilterNet worker thread panicked."))
                    })
                })
                .collect()
        });
        let mut output = Vec::with_capacity(samples.len());
        for result in results {
            output.extend(result?);
        }
        Ok(output)
    }

    fn check_rate(&self, sample_rate: usize) -> Result<()> {
        if sample_rate != self.model.sr {
            return Err(DspError::new(format!(
                "DeepFilterNet needs {} Hz audio, got {sample_rate} Hz. Resample before denoising.",
                self.model.sr
            )));
        }
        Ok(())
    }
}

fn run_stream(model: &mut DfTract, samples: &[f32]) -> Result<Vec<f32>> {
    let hop = model.hop_size;
    // The streaming model answers late by its STFT and lookahead; feed that many
    // extra zeros, then drop the same number from the start.
    let delay = model.fft_size - hop + model.lookahead * hop;
    let padded_length = (samples.len() + delay).div_ceil(hop) * hop;
    let mut noisy = Array2::<f32>::zeros((1, padded_length));
    noisy.row_mut(0).as_slice_mut().expect("contiguous row")[..samples.len()]
        .copy_from_slice(samples);
    let mut enhanced = Array2::<f32>::zeros((1, padded_length));

    for start in (0..padded_length).step_by(hop) {
        let frame = noisy.slice(ndarray::s![.., start..start + hop]);
        let output = enhanced.slice_mut(ndarray::s![.., start..start + hop]);
        model
            .process(frame, output)
            .map_err(|error| DspError::new(format!("DeepFilterNet enhancement failed: {error}")))?;
    }
    Ok(enhanced
        .row(0)
        .iter()
        .skip(delay)
        .take(samples.len())
        .copied()
        .collect())
}
