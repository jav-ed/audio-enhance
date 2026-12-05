//! Butterworth designs the way SciPy's `butter(..., output="sos")` builds them:
//! analog prototype poles, frequency transform, bilinear transform with prewarping.
//! Sections may be paired differently from SciPy's `zpk2sos`; a cascade of linear
//! sections gives the same result in any order, so only float rounding differs.

use num_complex::Complex64;

use super::sos::Section;
use crate::error::{DspError, Result};

/// High-pass whose -3 dB point is `cutoff_hz`. `order` must be even.
pub fn high_pass(order: usize, cutoff_hz: f64, sample_rate: f64) -> Result<Vec<Section>> {
    check_order(order)?;
    let warped = prewarp(cutoff_hz, sample_rate)?;
    // lp2hp: each pole p becomes w/p; all zeros move to s = 0; the gain stays 1 for
    // a Butterworth prototype, whose poles multiply to 1.
    let poles: Vec<Complex64> = prototype_poles(order).iter().map(|p| warped / p).collect();
    let zeros = vec![Complex64::new(0.0, 0.0); order];
    Ok(digital_sections(&zeros, &poles, 1.0))
}

/// Band-pass between `low_hz` and `high_hz`; the result has twice `order` poles.
pub fn band_pass(
    order: usize,
    low_hz: f64,
    high_hz: f64,
    sample_rate: f64,
) -> Result<Vec<Section>> {
    check_order(order)?;
    if !(0.0 < low_hz && low_hz < high_hz && high_hz < 0.5 * sample_rate) {
        return Err(DspError::new(format!(
            "Band-pass edges [{low_hz}, {high_hz}] Hz are invalid for sample rate {sample_rate} Hz."
        )));
    }
    let (low, high) = (
        prewarp(low_hz, sample_rate)?,
        prewarp(high_hz, sample_rate)?,
    );
    let (bandwidth, center) = (high - low, (low * high).sqrt());
    // lp2bp: each pole p splits into two around the center; `order` zeros go to s = 0.
    let mut poles = Vec::with_capacity(2 * order);
    for pole in prototype_poles(order) {
        let scaled = pole * bandwidth / 2.0;
        let spread = (scaled * scaled - center * center).sqrt();
        poles.push(scaled + spread);
        poles.push(scaled - spread);
    }
    let zeros = vec![Complex64::new(0.0, 0.0); order];
    Ok(digital_sections(
        &zeros,
        &poles,
        bandwidth.powi(order as i32),
    ))
}

fn check_order(order: usize) -> Result<()> {
    if order == 0 || !order.is_multiple_of(2) {
        return Err(DspError::new(format!(
            "Butterworth order must be a positive even number (whole biquads), got {order}."
        )));
    }
    Ok(())
}

// SciPy designs at fs = 2 after normalizing to Nyquist; the result is the same.
fn prewarp(frequency_hz: f64, sample_rate: f64) -> Result<f64> {
    let normalized = 2.0 * frequency_hz / sample_rate;
    if !(0.0 < normalized && normalized < 1.0) {
        return Err(DspError::new(format!(
            "Filter frequency {frequency_hz} Hz is invalid for sample rate {sample_rate} Hz."
        )));
    }
    Ok(4.0 * (std::f64::consts::PI * normalized / 2.0).tan())
}

fn prototype_poles(order: usize) -> Vec<Complex64> {
    let n = order as f64;
    (0..order)
        .map(|index| {
            let m = -n + 1.0 + 2.0 * index as f64;
            -Complex64::from_polar(1.0, std::f64::consts::PI * m / (2.0 * n))
        })
        .collect()
}

// Bilinear transform at fs = 2, then one section per conjugate pole pair. Zeros left
// over from the degree difference land at z = -1.
fn digital_sections(zeros: &[Complex64], poles: &[Complex64], gain: f64) -> Vec<Section> {
    let two_fs = Complex64::new(4.0, 0.0);
    let map = |s: &Complex64| (two_fs + s) / (two_fs - s);
    let numerator: Complex64 = zeros.iter().map(|z| two_fs - z).product();
    let denominator: Complex64 = poles.iter().map(|p| two_fs - p).product();
    let digital_gain = gain * (numerator / denominator).re;

    let mut digital_zeros: Vec<Complex64> = zeros.iter().map(map).collect();
    digital_zeros.resize(poles.len(), Complex64::new(-1.0, 0.0));
    // Each conjugate pair is kept once, by its upper half-plane member.
    let upper_poles: Vec<Complex64> = poles.iter().map(map).filter(|p| p.im > 0.0).collect();

    upper_poles
        .iter()
        .enumerate()
        .map(|(index, pole)| {
            let (z1, z2) = (digital_zeros[2 * index], digital_zeros[2 * index + 1]);
            let scale = if index == 0 { digital_gain } else { 1.0 };
            Section {
                b: [scale, -scale * (z1 + z2).re, scale * (z1 * z2).re],
                a: [-2.0 * pole.re, pole.norm_sqr()],
            }
        })
        .collect()
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::filters::sos_filter;

    const RATE: f64 = 48_000.0;

    fn gain_db(frequency_hz: f64) -> f64 {
        let tone: Vec<f64> = (0..RATE as usize)
            .map(|n| (2.0 * std::f64::consts::PI * frequency_hz * n as f64 / RATE).sin())
            .collect();
        let filtered = sos_filter(&high_pass(2, 70.0, RATE).unwrap(), &tone);
        // Skip the first half second: the filter's start-up transient.
        let rms = |x: &[f64]| (x.iter().map(|v| v * v).sum::<f64>() / x.len() as f64).sqrt();
        let half = RATE as usize / 2;
        20.0 * (rms(&filtered[half..]) / rms(&tone[half..])).log10()
    }

    // Guards the voice chain's rumble cut: an earlier "80 Hz" filter was really -12 dB
    // at 150 Hz and took the voice's warmth, and nothing caught it.
    #[test]
    fn high_pass_cuts_rumble_and_keeps_the_voice() {
        assert!(
            (gain_db(70.0) + 3.0).abs() < 0.3,
            "70 Hz: {}",
            gain_db(70.0)
        );
        assert!(gain_db(150.0) > -0.6, "150 Hz: {}", gain_db(150.0));
        assert!(gain_db(30.0) < -12.0, "30 Hz: {}", gain_db(30.0));
    }
}
