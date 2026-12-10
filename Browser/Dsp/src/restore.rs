use voice_dsp::{
    denoise_plan::{self, SAMPLE_RATE, WARM_UP_SECONDS},
    restore::{pause_reducer, speech, tone_match},
    spectral::{fir::OverlapAdd, welch::WelchScan},
};
use wasm_bindgen::prelude::*;

const RATE: f64 = SAMPLE_RATE as f64;

#[wasm_bindgen]
pub fn denoise_bounds(samples: usize) -> Vec<u32> {
    denoise_plan::bounds(
        samples,
        denoise_plan::segments_for(samples),
        WARM_UP_SECONDS,
    )
    .flat_map(|s| [s.input_start, s.core_start, s.core_end, s.input_end].map(|x| x as u32))
    .collect()
}

#[wasm_bindgen]
pub fn speech_frame() -> usize {
    speech::frame_samples(RATE)
}

#[wasm_bindgen]
pub fn max_speech_level(samples: &[f32]) -> f64 {
    let samples: Vec<_> = samples.iter().map(|&x| f64::from(x)).collect();
    samples
        .chunks_exact(speech_frame())
        .map(speech::frame_level)
        .fold(f64::NEG_INFINITY, f64::max)
}

#[wasm_bindgen]
pub struct ToneScan {
    before: WelchScan,
    after: WelchScan,
    threshold: f64,
}

#[wasm_bindgen]
impl ToneScan {
    #[wasm_bindgen(constructor)]
    pub fn new(loudest: f64) -> Result<Self, String> {
        if !loudest.is_finite() || loudest <= 10.0 * 1e-20f64.log10() {
            return Err(
                "Cannot find speech: the take is shorter than one 50 ms frame or silent.".into(),
            );
        }
        Ok(Self {
            before: WelchScan::new(RATE, tone_match::SEGMENT_LENGTH),
            after: WelchScan::new(RATE, tone_match::SEGMENT_LENGTH),
            threshold: loudest - speech::SPEECH_RANGE_DB,
        })
    }

    pub fn push(&mut self, before: &[f32], after: &[f32]) -> Result<(), String> {
        if before.len() != after.len() {
            return Err(format!(
                "Tone analysis received {} and {} samples. Expected equal blocks.",
                before.len(),
                after.len()
            ));
        }
        let before: Vec<_> = before.iter().map(|&x| f64::from(x)).collect();
        let after: Vec<_> = after.iter().map(|&x| f64::from(x)).collect();
        for (reference, denoised) in before
            .chunks_exact(speech_frame())
            .zip(after.chunks_exact(speech_frame()))
        {
            if speech::frame_level(reference) > self.threshold {
                self.before.push(reference);
                self.after.push(denoised);
            }
        }
        Ok(())
    }

    pub fn finish(self) -> Result<ToneFilter, String> {
        let before = self.before.finish().map_err(|e| e.to_string())?;
        let after = self.after.finish().map_err(|e| e.to_string())?;
        let taps =
            tone_match::taps_for_spectra(&before, &after, RATE).map_err(|e| e.to_string())?;
        Ok(ToneFilter(OverlapAdd::new(&taps)))
    }
}

#[wasm_bindgen]
pub struct ToneFilter(OverlapAdd);

#[wasm_bindgen]
impl ToneFilter {
    pub fn delay(&self) -> usize {
        self.0.delay()
    }

    pub fn block_len(&self) -> usize {
        self.0.block_len()
    }

    pub fn push(&mut self, samples: &[f32]) -> Result<Vec<f64>, String> {
        if samples.len() > self.0.block_len() {
            return Err(format!(
                "Tone match received {} samples, maximum is {}.",
                samples.len(),
                self.0.block_len()
            ));
        }
        let samples: Vec<_> = samples.iter().map(|&x| f64::from(x)).collect();
        Ok(self.0.push(&samples))
    }

    pub fn tail(&self) -> Vec<f64> {
        self.0.tail().to_vec()
    }
}

#[wasm_bindgen]
pub fn pause_context() -> Vec<u32> {
    let (before, after) = pause_reducer::context_samples(RATE);
    vec![before as u32, after as u32]
}

#[wasm_bindgen]
pub fn reduce_pauses(samples: &[f64]) -> Result<Vec<f64>, String> {
    pause_reducer::reduce_pauses(samples, RATE, pause_reducer::DEPTH_DB).map_err(|e| e.to_string())
}
