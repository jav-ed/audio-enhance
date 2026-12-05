//! Linear-phase FIR design and filtering: ports of SciPy's `firwin2` (Hamming window)
//! and of the centred part of a full convolution (`oaconvolve(x, taps)[delay:delay + n]`).

use rustfft::{num_complex::Complex, FftPlanner};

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
    let delay = (taps.len() - 1) / 2;
    let fft_length = (4 * taps.len()).next_power_of_two();
    let block = fft_length - taps.len() + 1;
    let mut planner = FftPlanner::<f64>::new();
    let forward = planner.plan_fft_forward(fft_length);
    let inverse = planner.plan_fft_inverse(fft_length);

    let mut kernel: Vec<Complex<f64>> = taps.iter().map(|&t| Complex::new(t, 0.0)).collect();
    kernel.resize(fft_length, Complex::new(0.0, 0.0));
    forward.process(&mut kernel);

    // Overlap-add of the full convolution, then the centred slice.
    let mut full = vec![0.0; samples.len() + taps.len() - 1];
    let mut buffer = vec![Complex::new(0.0, 0.0); fft_length];
    for start in (0..samples.len()).step_by(block) {
        let chunk = &samples[start..(start + block).min(samples.len())];
        buffer.fill(Complex::new(0.0, 0.0));
        for (slot, &value) in buffer.iter_mut().zip(chunk) {
            slot.re = value;
        }
        forward.process(&mut buffer);
        for (bin, &weight) in buffer.iter_mut().zip(&kernel) {
            *bin *= weight;
        }
        inverse.process(&mut buffer);
        for (offset, bin) in buffer.iter().take(chunk.len() + taps.len() - 1).enumerate() {
            full[start + offset] += bin.re / fft_length as f64;
        }
    }
    full[delay..delay + samples.len()].to_vec()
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
