//! RBJ Audio EQ Cookbook bands, ported from the Python `stages/eq.py` (in git history).

use std::f64::consts::PI;

use super::sos::{sos_filter, Section};
use crate::error::{DspError, Result};

/// Bell boost or cut: the chain's mud cut and presence boost.
pub fn peaking(
    samples: &[f64],
    sample_rate: f64,
    frequency_hz: f64,
    gain_db: f64,
    q: f64,
) -> Result<Vec<f64>> {
    Ok(sos_filter(
        &[peaking_section(sample_rate, frequency_hz, gain_db, q)?],
        samples,
    ))
}

pub(crate) fn peaking_section(
    sample_rate: f64,
    frequency_hz: f64,
    gain_db: f64,
    q: f64,
) -> Result<Section> {
    check_frequency(frequency_hz, sample_rate)?;
    if q <= 0.0 {
        return Err(DspError::new(format!("EQ Q must be positive, got {q}.")));
    }
    let a = 10f64.powf(gain_db / 40.0);
    let omega = 2.0 * PI * frequency_hz / sample_rate;
    let (cos_omega, alpha) = (omega.cos(), omega.sin() / (2.0 * q));
    Ok(Section::from_raw(
        [1.0 + alpha * a, -2.0 * cos_omega, 1.0 - alpha * a],
        [1.0 + alpha / a, -2.0 * cos_omega, 1.0 - alpha / a],
    ))
}

/// High shelf with the cookbook's slope parameter: the chain's air boost.
pub fn high_shelf(
    samples: &[f64],
    sample_rate: f64,
    frequency_hz: f64,
    gain_db: f64,
    slope: f64,
) -> Result<Vec<f64>> {
    Ok(sos_filter(
        &[high_shelf_section(
            sample_rate,
            frequency_hz,
            gain_db,
            slope,
        )?],
        samples,
    ))
}

pub(crate) fn high_shelf_section(
    sample_rate: f64,
    frequency_hz: f64,
    gain_db: f64,
    slope: f64,
) -> Result<Section> {
    check_frequency(frequency_hz, sample_rate)?;
    if slope <= 0.0 {
        return Err(DspError::new(format!(
            "EQ shelf slope must be positive, got {slope}."
        )));
    }
    let a = 10f64.powf(gain_db / 40.0);
    let omega = 2.0 * PI * frequency_hz / sample_rate;
    let cos_omega = omega.cos();
    let alpha = omega.sin() / 2.0 * ((a + 1.0 / a) * (1.0 / slope - 1.0) + 2.0).sqrt();
    let two_sqrt_a_alpha = 2.0 * a.sqrt() * alpha;
    Ok(Section::from_raw(
        [
            a * ((a + 1.0) + (a - 1.0) * cos_omega + two_sqrt_a_alpha),
            -2.0 * a * ((a - 1.0) + (a + 1.0) * cos_omega),
            a * ((a + 1.0) + (a - 1.0) * cos_omega - two_sqrt_a_alpha),
        ],
        [
            (a + 1.0) - (a - 1.0) * cos_omega + two_sqrt_a_alpha,
            2.0 * ((a - 1.0) - (a + 1.0) * cos_omega),
            (a + 1.0) - (a - 1.0) * cos_omega - two_sqrt_a_alpha,
        ],
    ))
}

fn check_frequency(frequency_hz: f64, sample_rate: f64) -> Result<()> {
    if !(0.0 < frequency_hz && frequency_hz < 0.5 * sample_rate) {
        return Err(DspError::new(format!(
            "EQ frequency {frequency_hz} Hz is invalid for sample rate {sample_rate} Hz."
        )));
    }
    Ok(())
}
