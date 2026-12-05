//! Port of the Python `stages/de_esser.py` (in git history): split out the sibilant band, compress only that
//! band, put it back. Everything outside the band passes through untouched.

use super::compressor::{compress, Compressor};
use crate::error::Result;
use crate::filters::{butterworth, sos_filter};

pub fn de_ess(
    samples: &[f64],
    sample_rate: f64,
    band_low_hz: f64,
    band_high_hz: f64,
    threshold_db: f64,
    ratio: f64,
) -> Result<Vec<f64>> {
    let sections = butterworth::band_pass(2, band_low_hz, band_high_hz, sample_rate)?;
    let band = sos_filter(&sections, samples);
    let settings = Compressor {
        threshold_db,
        ratio,
        knee_width_db: 6.0,
        attack_ms: 2.0,
        release_ms: 40.0,
    };
    let ducked = compress(&band, sample_rate, settings)?;
    Ok(samples
        .iter()
        .zip(&band)
        .zip(&ducked)
        .map(|((x, b), d)| x - b + d)
        .collect())
}
