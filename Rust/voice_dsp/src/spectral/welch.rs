//! Power spectrum by Welch's method, as SciPy's `welch` with its defaults: periodic
//! Hann window, half overlap, constant detrend, no padding.
//!
//! Returns unscaled power per bin. The restore stages only use ratios of two spectra,
//! where SciPy's density scaling cancels; DC and Nyquist, where its one-sided
//! doubling differs, are never inside a band they read.

use rustfft::{num_complex::Complex, FftPlanner};

use crate::error::{DspError, Result};

pub struct Spectrum {
    /// Power per bin, `segment_length / 2 + 1` bins.
    pub power: Vec<f64>,
    pub bin_hz: f64,
}

impl Spectrum {
    /// Summed power of the bins with `low_hz <= frequency < high_hz`.
    pub fn band_power(&self, low_hz: f64, high_hz: f64) -> f64 {
        self.power
            .iter()
            .enumerate()
            .filter(|&(bin, _)| {
                let frequency = bin as f64 * self.bin_hz;
                frequency >= low_hz && frequency < high_hz
            })
            .map(|(_, power)| power)
            .sum()
    }
}

pub fn welch(samples: &[f64], sample_rate: f64, segment_length: usize) -> Result<Spectrum> {
    if samples.len() < segment_length {
        return Err(DspError::new(format!(
            "A Welch spectrum needs at least {segment_length} samples, got {}.",
            samples.len()
        )));
    }
    let step = segment_length / 2;
    let window: Vec<f64> = (0..segment_length)
        .map(|n| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * n as f64 / segment_length as f64).cos())
        .collect();
    let fft = FftPlanner::<f64>::new().plan_fft_forward(segment_length);
    let mut power = vec![0.0; segment_length / 2 + 1];
    let mut buffer = vec![Complex::new(0.0, 0.0); segment_length];
    for start in (0..=samples.len() - segment_length).step_by(step) {
        let segment = &samples[start..start + segment_length];
        let mean = segment.iter().sum::<f64>() / segment_length as f64;
        for ((slot, &value), &weight) in buffer.iter_mut().zip(segment).zip(&window) {
            *slot = Complex::new((value - mean) * weight, 0.0);
        }
        fft.process(&mut buffer);
        for (total, bin) in power.iter_mut().zip(&buffer) {
            *total += bin.norm_sqr();
        }
    }
    Ok(Spectrum {
        power,
        bin_hz: sample_rate / segment_length as f64,
    })
}
