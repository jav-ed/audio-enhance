//! Power spectrum by Welch's method, as SciPy's `welch` with its defaults: periodic
//! Hann window, half overlap, constant detrend, no padding.
//!
//! Returns unscaled power per bin. The restore stages only use ratios of two spectra,
//! where SciPy's density scaling cancels; DC and Nyquist, where its one-sided
//! doubling differs, are never inside a band they read.

use std::sync::Arc;

use rustfft::{num_complex::Complex, Fft, FftPlanner};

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
    let mut scan = WelchScan::new(sample_rate, segment_length);
    for block in samples.chunks(segment_length) {
        scan.push(block);
    }
    scan.finish()
}

/// Welch accumulation keeps only enough input for the next overlapping segment.
pub struct WelchScan {
    bin_hz: f64,
    power: Vec<f64>,
    window: Vec<f64>,
    fft: Arc<dyn Fft<f64>>,
    scratch: Vec<Complex<f64>>,
    buffer: Vec<Complex<f64>>,
    pending: Vec<f64>,
    seen: usize,
}

impl WelchScan {
    pub fn new(sample_rate: f64, length: usize) -> Self {
        assert!(length >= 2, "A Welch segment needs at least two samples.");
        let window = (0..length)
            .map(|n| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * n as f64 / length as f64).cos())
            .collect();
        let fft = FftPlanner::<f64>::new().plan_fft_forward(length);
        let zero = Complex::new(0.0, 0.0);
        Self {
            bin_hz: sample_rate / length as f64,
            power: vec![0.0; length / 2 + 1],
            window,
            scratch: vec![zero; fft.get_inplace_scratch_len()],
            fft,
            buffer: vec![zero; length],
            pending: Vec::new(),
            seen: 0,
        }
    }

    pub fn push(&mut self, samples: &[f64]) {
        self.seen += samples.len();
        self.pending.extend_from_slice(samples);
        let length = self.window.len();
        let mut start = 0;
        while start + length <= self.pending.len() {
            let segment = &self.pending[start..start + length];
            let mean = segment.iter().sum::<f64>() / length as f64;
            for ((slot, &value), &weight) in self.buffer.iter_mut().zip(segment).zip(&self.window) {
                *slot = Complex::new((value - mean) * weight, 0.0);
            }
            self.fft
                .process_with_scratch(&mut self.buffer, &mut self.scratch);
            for (total, bin) in self.power.iter_mut().zip(&self.buffer) {
                *total += bin.norm_sqr();
            }
            start += length / 2;
        }
        self.pending.copy_within(start.., 0);
        self.pending.truncate(self.pending.len() - start);
    }

    pub fn finish(self) -> Result<Spectrum> {
        if self.seen < self.window.len() {
            return Err(DspError::new(format!(
                "A Welch spectrum needs at least {} samples, got {}.",
                self.window.len(),
                self.seen
            )));
        }
        Ok(Spectrum {
            power: self.power,
            bin_hz: self.bin_hz,
        })
    }
}
