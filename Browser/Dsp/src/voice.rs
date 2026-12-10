use voice_dsp::{
    denoise_plan::SAMPLE_RATE,
    loudness::{self, EnergyScan, LoudnessGate},
    true_peak::{self, Limiter},
    voice_chain::{self, VoiceStages},
};
use wasm_bindgen::prelude::*;

const RATE: f64 = SAMPLE_RATE as f64;

#[wasm_bindgen]
pub struct Meter {
    scan: EnergyScan,
    gate: LoudnessGate,
}

#[wasm_bindgen]
impl Meter {
    #[wasm_bindgen(constructor)]
    pub fn new(samples: usize) -> Result<Self, String> {
        let scan = EnergyScan::new(samples, RATE).map_err(|e| e.to_string())?;
        Ok(Self {
            scan,
            gate: LoudnessGate::default(),
        })
    }

    pub fn measure_input(&mut self, samples: &[f32], divisor: f32) -> Vec<f64> {
        let energies = self
            .scan
            .push(samples.iter().map(|&x| f64::from(x / divisor)));
        self.gate.push(&energies);
        energies
    }

    pub fn measure_delivery(&mut self, samples: &[f64]) -> Vec<f64> {
        let energies = self.scan.push(samples.iter().copied());
        self.gate.push(&energies);
        energies
    }

    pub fn start_relative(&mut self) -> Result<(), String> {
        self.gate.start_relative().map_err(|e| e.to_string())
    }

    pub fn replay(&mut self, energies: &[f64]) {
        self.gate.push(energies);
    }

    pub fn lufs(&self) -> Result<f64, String> {
        self.gate.finish().map_err(|e| e.to_string())
    }
}

#[wasm_bindgen]
pub fn apply_working_gain(samples: &[f32], divisor: f32, integrated_lufs: f64) -> Vec<f32> {
    let gain = loudness::gain_to(integrated_lufs, voice_chain::WORKING_LUFS);
    samples
        .iter()
        .map(|&x| (f64::from(x / divisor) * gain) as f32)
        .collect()
}

#[wasm_bindgen]
pub fn apply_delivery_gain(samples: &[f64], integrated_lufs: f64) -> Vec<f64> {
    let gain = loudness::gain_to(integrated_lufs, voice_chain::DELIVERY_LUFS);
    samples.iter().map(|&x| x * gain).collect()
}

#[wasm_bindgen]
pub struct Dynamics(VoiceStages);

#[wasm_bindgen]
impl Dynamics {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Result<Self, String> {
        Ok(Self(VoiceStages::new(RATE).map_err(|e| e.to_string())?))
    }

    pub fn process(&mut self, samples: &[f64]) -> Vec<f64> {
        self.0.process(samples)
    }
}

#[wasm_bindgen]
pub struct PeakLimiter(Limiter);

#[wasm_bindgen]
impl PeakLimiter {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Self {
        Self(Limiter::new(
            RATE,
            voice_chain::CEILING_DBTP,
            voice_chain::LIMITER_HOLD_MS,
        ))
    }

    pub fn peak_context(&self) -> usize {
        true_peak::PEAK_CONTEXT
    }

    pub fn context(&self) -> usize {
        self.0.context_samples()
    }

    pub fn passes(&self) -> usize {
        true_peak::MAX_PASSES
    }

    pub fn exceeds_ceiling(&self, samples: &[f64], from: usize, count: usize) -> bool {
        self.0.exceeds_ceiling(samples, from, count)
    }

    pub fn input_peak(&self, samples: &[f32], from: usize, count: usize) -> f64 {
        let samples: Vec<_> = samples.iter().map(|&x| f64::from(x)).collect();
        self.0.max_peak(&samples, from, count)
    }

    pub fn preview_gain(&self, lufs: f64, divisor: f32, peak: f64) -> f64 {
        let gain = loudness::gain_to(lufs, voice_chain::DELIVERY_LUFS) / f64::from(divisor);
        self.0.bounded_gain(gain, peak)
    }

    pub fn attenuate(&self, samples: &mut [f64]) {
        self.0.attenuate(samples);
    }
}
