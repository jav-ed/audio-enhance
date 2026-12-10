use wasm_bindgen::prelude::*;

use crate::attn::{AttnLimiter, NOISY_FRAME_OFFSET};
use crate::stft::{Analysis, Synthesis, HOP, SPEC_LEN};
use voice_dsp::voice_chain::DENOISE_ATTENUATION_LIMIT_DB;

#[wasm_bindgen]
pub fn hop_size() -> usize {
    HOP
}

#[wasm_bindgen]
pub fn latency_samples() -> usize {
    // One hop of overlap-add delay plus the model's four-frame group delay.
    (NOISY_FRAME_OFFSET + 1) * HOP
}

#[wasm_bindgen]
pub struct Frames {
    analysis: Analysis,
    synthesis: Synthesis,
    attenuation: AttnLimiter,
    noisy: [f32; SPEC_LEN],
}

#[wasm_bindgen]
impl Frames {
    #[wasm_bindgen(constructor)]
    pub fn new() -> Frames {
        let mut attenuation = AttnLimiter::new();
        attenuation.set_db(DENOISE_ATTENUATION_LIMIT_DB);
        Frames {
            analysis: Analysis::new(),
            synthesis: Synthesis::new(),
            attenuation,
            noisy: [0.0; SPEC_LEN],
        }
    }

    pub fn analyze(&mut self, hop: &[f32]) -> Result<Vec<f32>, String> {
        if hop.len() != HOP {
            return Err(format!(
                "DPDFNet analysis needs {HOP} samples, got {}.",
                hop.len()
            ));
        }
        self.analysis.push_hop(hop, &mut self.noisy);
        Ok(self.noisy.to_vec())
    }

    pub fn synthesize(&mut self, enhanced: &[f32]) -> Result<Vec<f32>, String> {
        let mut enhanced: [f32; SPEC_LEN] = enhanced.try_into().map_err(|_| {
            format!(
                "DPDFNet returned {} spectrum values, expected {SPEC_LEN}.",
                enhanced.len()
            )
        })?;
        self.attenuation.apply(&self.noisy, &mut enhanced);
        let mut hop = [0.0; HOP];
        self.synthesis.add_frame(&enhanced, &mut hop);
        Ok(hop.to_vec())
    }
}
