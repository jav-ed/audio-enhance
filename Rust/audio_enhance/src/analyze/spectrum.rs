//! Tonal balance of speech: named bands relative to the core of the voice. Port of the
//! Python `analysis/spectrum.py` (in git history), framed like SciPy's `stft` defaults (periodic Hann, half
//! overlap, half a window of zeros at both ends, zero padding to a whole frame).

use rustfft::{num_complex::Complex, FftPlanner};

use super::levels::percentile;
use crate::error::{Error, Result};

/// Each band is reported relative to the core, so a level change of the whole file
/// does not move it; only a change of tone does.
const CORE_BAND: (f64, f64) = (300.0, 1200.0);
pub const BANDS: [(&str, f64, f64); 4] = [
    ("body", 80.0, 300.0),
    ("presence", 2000.0, 5000.0),
    ("sibilance", 5000.0, 8000.0),
    ("air", 8000.0, 12000.0),
];
// Frames above this energy percentile count as speech; pauses would skew the balance.
const SPEECH_PERCENTILE: f64 = 60.0;
const FFT_SIZE: usize = 4096;

/// Band name and dB relative to the core band, in `BANDS` order.
pub fn band_balance_db(samples: &[f64], sample_rate: f64) -> Result<Vec<(&'static str, f64)>> {
    let highest = BANDS.iter().map(|band| band.2).fold(0.0, f64::max);
    if sample_rate / 2.0 < highest {
        return Err(Error::new(format!(
            "Could not measure tonal balance: {sample_rate} Hz audio has no content up to \
             {highest:.0} Hz (the air band). Use at least {:.0} Hz.",
            2.0 * highest
        )));
    }
    if samples.len() < 4 * FFT_SIZE {
        return Err(Error::new(format!(
            "Could not measure tonal balance: {} samples is too short.",
            samples.len()
        )));
    }
    // Two passes instead of keeping every frame: 30 minutes would hold 2 GB of spectra.
    let mut frame_db = Vec::new();
    stft_power(samples, |power| {
        frame_db.push(10.0 * (power.iter().sum::<f64>() + 1e-20).log10())
    });
    let threshold = percentile(&mut frame_db.clone(), SPEECH_PERCENTILE);
    let mut mean = vec![0.0; FFT_SIZE / 2 + 1];
    let (mut frame, mut speech_frames) = (0, 0);
    stft_power(samples, |power| {
        if frame_db[frame] > threshold {
            mean.iter_mut()
                .zip(power)
                .for_each(|(total, value)| *total += value);
            speech_frames += 1;
        }
        frame += 1;
    });
    mean.iter_mut()
        .for_each(|total| *total /= speech_frames as f64);
    let bin_hz = sample_rate / FFT_SIZE as f64;
    let band_db = |low: f64, high: f64| {
        let power: f64 = mean
            .iter()
            .enumerate()
            .filter(|&(bin, _)| (low..high).contains(&(bin as f64 * bin_hz)))
            .map(|(_, power)| power)
            .sum();
        10.0 * (power + 1e-20).log10()
    };
    let core = band_db(CORE_BAND.0, CORE_BAND.1);
    Ok(BANDS
        .iter()
        .map(|&(name, low, high)| (name, band_db(low, high) - core))
        .collect())
}

// Calls `each` with |STFT|^2 of every frame. SciPy's scaling by the window sum is
// left out: it cancels in the band ratios.
fn stft_power(samples: &[f64], mut each: impl FnMut(&[f64])) {
    let step = FFT_SIZE / 2;
    let mut padded = vec![0.0; step];
    padded.extend_from_slice(samples);
    padded.extend(std::iter::repeat_n(0.0, step));
    let missing = (FFT_SIZE - (padded.len() - FFT_SIZE) % step) % step;
    padded.extend(std::iter::repeat_n(0.0, missing));

    let window: Vec<f64> = (0..FFT_SIZE)
        .map(|n| 0.5 - 0.5 * (2.0 * std::f64::consts::PI * n as f64 / FFT_SIZE as f64).cos())
        .collect();
    let fft = FftPlanner::<f64>::new().plan_fft_forward(FFT_SIZE);
    let mut buffer = vec![Complex::new(0.0, 0.0); FFT_SIZE];
    let mut power = vec![0.0; FFT_SIZE / 2 + 1];
    for start in (0..=padded.len() - FFT_SIZE).step_by(step) {
        for ((slot, &value), &weight) in buffer.iter_mut().zip(&padded[start..]).zip(&window) {
            *slot = Complex::new(value * weight, 0.0);
        }
        fft.process(&mut buffer);
        power
            .iter_mut()
            .zip(&buffer)
            .for_each(|(slot, bin)| *slot = bin.norm_sqr());
        each(&power);
    }
}
