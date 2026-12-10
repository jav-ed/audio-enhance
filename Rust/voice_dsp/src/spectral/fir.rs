//! Linear-phase FIR design and filtering: ports of SciPy's `firwin2` (Hamming window)
//! and of the centred part of a full convolution (`oaconvolve(x, taps)[delay:delay + n]`).

use std::sync::Arc;

use rustfft::{num_complex::Complex, Fft, FftPlanner};

use crate::error::{DspError, Result};

/// Taps of an odd-length FIR whose gain follows `gains` at `frequencies_hz`, linearly
/// interpolated in between. The first frequency must be 0 and the last Nyquist.
pub fn firwin2(
    taps: usize,
    frequencies_hz: &[f64],
    gains: &[f64],
    sample_rate: f64,
) -> Result<Vec<f64>> {
    let nyquist = sample_rate / 2.0;
    if taps.is_multiple_of(2) {
        return Err(DspError::new(format!(
            "firwin2 needs an odd number of taps, got {taps}."
        )));
    }
    if frequencies_hz.len() != gains.len()
        || frequencies_hz.first() != Some(&0.0)
        || frequencies_hz.last() != Some(&nyquist)
        || frequencies_hz.windows(2).any(|pair| pair[1] <= pair[0])
    {
        return Err(DspError::new(
            "firwin2 needs one gain per frequency, rising from 0 Hz to Nyquist.",
        ));
    }
    // SciPy's grid: 1 + the next power of two at or above the tap count.
    let grid = 1 + taps.next_power_of_two();
    let fft_length = 2 * (grid - 1);
    let normalized: Vec<f64> = frequencies_hz.iter().map(|f| f / nyquist).collect();
    let mut spectrum = vec![Complex::new(0.0, 0.0); fft_length];
    for (index, slot) in spectrum.iter_mut().take(grid).enumerate() {
        let x = index as f64 / (grid - 1) as f64;
        let gain = interpolate(x, &normalized, gains);
        let phase = -((taps - 1) as f64 / 2.0) * std::f64::consts::PI * x;
        *slot = Complex::from_polar(gain, phase);
    }
    // irfft: Hermitian mirror; like NumPy, the imaginary parts at DC and Nyquist are dropped.
    spectrum[0].im = 0.0;
    spectrum[grid - 1].im = 0.0;
    for index in 1..grid - 1 {
        spectrum[fft_length - index] = spectrum[index].conj();
    }
    FftPlanner::<f64>::new()
        .plan_fft_inverse(fft_length)
        .process(&mut spectrum);
    Ok((0..taps)
        .map(|n| {
            let hamming =
                0.54 - 0.46 * (2.0 * std::f64::consts::PI * n as f64 / (taps - 1) as f64).cos();
            spectrum[n].re / fft_length as f64 * hamming
        })
        .collect())
}

/// Filter with a linear-phase FIR and compensate its delay: the output lines up with
/// the input and has the same length.
pub fn filter_zero_delay(samples: &[f64], taps: &[f64]) -> Vec<f64> {
    let mut filter = OverlapAdd::new(taps);
    let delay = filter.delay();
    let mut full = Vec::with_capacity(samples.len() + taps.len() - 1);
    for chunk in samples.chunks(filter.block_len()) {
        full.extend(filter.push(chunk));
    }
    full.extend(filter.tail());
    full.copy_within(delay..delay + samples.len(), 0);
    full.truncate(samples.len());
    full
}

/// Causal convolution blocks. Use `block_len` for alignment with `filter_zero_delay`;
/// take the final tail and drop `delay` samples at each end for centered output.
pub struct OverlapAdd {
    forward: Arc<dyn Fft<f64>>,
    inverse: Arc<dyn Fft<f64>>,
    kernel: Vec<Complex<f64>>,
    buffer: Vec<Complex<f64>>,
    scratch: Vec<Complex<f64>>,
    tail: Vec<f64>,
}

impl OverlapAdd {
    pub fn new(taps: &[f64]) -> Self {
        let length = (4 * taps.len()).next_power_of_two();
        let mut planner = FftPlanner::<f64>::new();
        let forward = planner.plan_fft_forward(length);
        let inverse = planner.plan_fft_inverse(length);
        let zero = Complex::new(0.0, 0.0);
        let mut scratch = vec![
            zero;
            forward
                .get_inplace_scratch_len()
                .max(inverse.get_inplace_scratch_len())
        ];
        let mut kernel: Vec<_> = taps.iter().map(|&t| Complex::new(t, 0.0)).collect();
        kernel.resize(length, zero);
        forward.process_with_scratch(&mut kernel, &mut scratch);
        Self {
            forward,
            inverse,
            buffer: vec![zero; length],
            kernel,
            scratch,
            tail: vec![0.0; taps.len() - 1],
        }
    }

    pub fn block_len(&self) -> usize {
        self.buffer.len() - self.tail.len()
    }

    pub fn delay(&self) -> usize {
        self.tail.len() / 2
    }

    pub fn push(&mut self, chunk: &[f64]) -> Vec<f64> {
        assert!(
            chunk.len() <= self.block_len(),
            "FIR block exceeds FFT length."
        );
        self.buffer.fill(Complex::new(0.0, 0.0));
        for (slot, &value) in self.buffer.iter_mut().zip(chunk) {
            slot.re = value;
        }
        self.forward
            .process_with_scratch(&mut self.buffer, &mut self.scratch);
        for (bin, &weight) in self.buffer.iter_mut().zip(&self.kernel) {
            *bin *= weight;
        }
        self.inverse
            .process_with_scratch(&mut self.buffer, &mut self.scratch);
        let scale = self.buffer.len() as f64;
        let mut out: Vec<_> = self.buffer[..chunk.len() + self.tail.len()]
            .iter()
            .map(|bin| bin.re / scale)
            .collect();
        for (sample, &tail) in out.iter_mut().zip(&self.tail) {
            *sample = tail + *sample;
        }
        self.tail.copy_from_slice(&out[chunk.len()..]);
        out.truncate(chunk.len());
        out
    }

    pub fn tail(&self) -> &[f64] {
        &self.tail
    }
}

// np.interp: linear between points, held flat outside them.
fn interpolate(x: f64, xs: &[f64], ys: &[f64]) -> f64 {
    let upper = xs
        .partition_point(|&point| point <= x)
        .clamp(1, xs.len() - 1);
    let (x0, x1, y0, y1) = (xs[upper - 1], xs[upper], ys[upper - 1], ys[upper]);
    if x <= x0 {
        return y0;
    }
    if x >= x1 {
        return y1;
    }
    y0 + (y1 - y0) * (x - x0) / (x1 - x0)
}
