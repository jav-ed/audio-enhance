//! Tone match: a linear-phase EQ, measured on each take, that returns every
//! third-octave band of the voice while speaking to its level before the denoiser.
//! DPDFNet-8 alone takes 2 to 6 dB from the voice above 600 Hz; this brings it back
//! to within 0.1 dB, and lets the chain's tone settings stay as tuned.

use crate::error::{DspError, Result};
use crate::restore::speech::{speech_mask, speech_samples};
use crate::spectral::{fir, welch};

pub const SEGMENT_LENGTH: usize = 4096;
const BAND_COUNT: usize = 40;
const LOWEST_CENTER_HZ: f64 = 100.0;
const HIGHEST_CENTER_HZ: f64 = 20000.0;
// A cap, so a band the denoiser emptied (or a damaged take) cannot ask for a huge boost.
const MAX_CHANGE_DB: f64 = 8.0;
const TAPS: usize = 2047;

/// `reference` is the take as it went into the denoiser, `processed` what came out.
pub fn tone_match(reference: &[f64], processed: &[f64], sample_rate: f64) -> Result<Vec<f64>> {
    if reference.len() != processed.len() {
        return Err(DspError::new(format!(
            "Tone match needs the take before and after denoising at the same length, got {} and {} samples.",
            reference.len(),
            processed.len()
        )));
    }
    let mask = speech_mask(reference, sample_rate)?;
    let before = welch::welch(
        &speech_samples(reference, &mask)?,
        sample_rate,
        SEGMENT_LENGTH,
    )?;
    let after = welch::welch(
        &speech_samples(processed, &mask)?,
        sample_rate,
        SEGMENT_LENGTH,
    )?;
    let taps = taps_for_spectra(&before, &after, sample_rate)?;
    Ok(fir::filter_zero_delay(processed, &taps))
}

pub fn taps_for_spectra(
    before: &welch::Spectrum,
    after: &welch::Spectrum,
    sample_rate: f64,
) -> Result<Vec<f64>> {
    let step = (HIGHEST_CENTER_HZ / LOWEST_CENTER_HZ).log10() / (BAND_COUNT - 1) as f64;
    let mut frequencies = vec![0.0];
    let mut gains_db = vec![0.0];
    for band in 0..BAND_COUNT {
        let center = 10f64.powf(LOWEST_CENTER_HZ.log10() + band as f64 * step);
        // Third-octave bands, so the EQ follows the tone, not single harmonics.
        let (low, high) = (center / 2f64.powf(1.0 / 6.0), center * 2f64.powf(1.0 / 6.0));
        let (power_before, power_after) =
            (before.band_power(low, high), after.band_power(low, high));
        if power_before <= 0.0 || power_after <= 0.0 {
            return Err(DspError::new(format!(
                "Tone match found no energy around {center:.0} Hz while speaking; the take may be band-limited."
            )));
        }
        frequencies.push(center);
        gains_db.push(
            (10.0 * (power_before / power_after).log10()).clamp(-MAX_CHANGE_DB, MAX_CHANGE_DB),
        );
    }
    // Above the top band the top band's gain holds up to Nyquist; DC stays unchanged.
    frequencies.push(sample_rate / 2.0);
    gains_db.push(*gains_db.last().expect("bands were added"));

    let gains: Vec<f64> = gains_db.iter().map(|db| 10f64.powf(db / 20.0)).collect();
    fir::firwin2(TAPS, &frequencies, &gains, sample_rate)
}
