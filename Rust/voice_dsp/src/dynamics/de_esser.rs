//! Port of the Python `stages/de_esser.py` (in git history): split out the sibilant band, compress only that
//! band, put it back. Everything outside the band passes through untouched.

use super::compressor::{Compressor, Envelope};
use crate::error::Result;
use crate::filters::{butterworth, sos::Cascade};

pub fn de_ess(
    samples: &[f64],
    sample_rate: f64,
    band_low_hz: f64,
    band_high_hz: f64,
    threshold_db: f64,
    ratio: f64,
) -> Result<Vec<f64>> {
    let mut de_esser = DeEsser::new(sample_rate, band_low_hz, band_high_hz, threshold_db, ratio)?;
    Ok(samples
        .iter()
        .map(|&sample| de_esser.push(sample))
        .collect())
}

pub(crate) struct DeEsser {
    band: Cascade,
    compressor: Envelope,
}

impl DeEsser {
    pub(crate) fn new(
        sample_rate: f64,
        low_hz: f64,
        high_hz: f64,
        threshold_db: f64,
        ratio: f64,
    ) -> Result<Self> {
        let sections = butterworth::band_pass(2, low_hz, high_hz, sample_rate)?;
        let compressor = Envelope::new(
            sample_rate,
            Compressor {
                threshold_db,
                ratio,
                knee_width_db: 6.0,
                attack_ms: 2.0,
                release_ms: 40.0,
            },
        )?;
        Ok(Self {
            band: Cascade::new(&sections),
            compressor,
        })
    }

    pub(crate) fn push(&mut self, sample: f64) -> f64 {
        let band = self.band.push(sample);
        sample - band + self.compressor.push(band)
    }
}
