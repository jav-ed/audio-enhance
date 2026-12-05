//! True peak: 4x oversampled peak detection and a limiter that holds a true-peak
//! ceiling. Port of the Python `stages/true_peak.py` (in git history), whose oversampling is SciPy's
//! `resample_poly(x, 4, 1)`: the same 81-tap Kaiser-windowed (beta 5) low-pass,
//! computed here phase by phase so a long file never needs 4x its samples in memory.

use std::collections::VecDeque;

use crate::error::{DspError, Result};

const OVERSAMPLE: usize = 4;
// SciPy's half length for up = 4: 10 taps per phase on each side.
const HALF_LENGTH: usize = 10 * OVERSAMPLE;
const KAISER_BETA: f64 = 5.0;
// Gain changes can create a small new overshoot; a few passes settle it.
const MAX_PASSES: usize = 4;
const SAFETY_DB: f64 = 0.02;

/// For each sample, the largest absolute value among its 4 oversampled points.
pub fn oversampled_peaks(samples: &[f64]) -> Vec<f64> {
    let taps = interpolation_taps();
    let length = samples.len() as isize;
    (0..length)
        .map(|index| {
            (0..OVERSAMPLE)
                .map(|phase| {
                    // Output 4i + p uses taps p, p + 4, ... against samples i + 10, i + 9, ...
                    let mut sum = 0.0;
                    for (step, tap) in taps.iter().skip(phase).step_by(OVERSAMPLE).enumerate() {
                        let source = index + (HALF_LENGTH / OVERSAMPLE) as isize - step as isize;
                        if (0..length).contains(&source) {
                            sum += tap * samples[source as usize];
                        }
                    }
                    sum.abs()
                })
                .fold(0.0, f64::max)
        })
        .collect()
}

pub fn true_peak_db(samples: &[f64]) -> Result<f64> {
    let peak = oversampled_peaks(samples).into_iter().fold(0.0, f64::max);
    if peak == 0.0 {
        return Err(DspError::new(
            "Could not measure true peak: the signal is digital silence.",
        ));
    }
    Ok(20.0 * peak.log10())
}

/// Lower the gain around every over until the true peak is at or below the ceiling.
pub fn limit(
    samples: &[f64],
    sample_rate: f64,
    ceiling_dbtp: f64,
    hold_ms: f64,
) -> Result<Vec<f64>> {
    let target = 10f64.powf((ceiling_dbtp - SAFETY_DB) / 20.0);
    let ceiling = 10f64.powf(ceiling_dbtp / 20.0);
    // A window on both sides: the gain is already down before a peak arrives
    // (lookahead) and stays down until it has passed (hold).
    let radius = ((sample_rate * hold_ms / 1000.0) as usize).max(1);
    let mut limited = samples.to_vec();
    for _ in 0..MAX_PASSES {
        let peaks = oversampled_peaks(&limited);
        if peaks.iter().fold(0.0, |a: f64, &b| a.max(b)) <= ceiling {
            return Ok(limited);
        }
        let gain: Vec<f64> = window_maximum(&peaks, radius)
            .into_iter()
            .map(|nearby| (target / nearby.max(1e-12)).min(1.0))
            .collect();
        // Ramp instead of step: each smoothed value averages gains that already cover
        // its own sample, so it never reduces less than needed.
        for (value, gain) in limited.iter_mut().zip(window_mean(&gain, radius)) {
            *value *= gain;
        }
    }
    let final_db = true_peak_db(&limited)?;
    if final_db <= ceiling_dbtp {
        return Ok(limited);
    }
    Err(DspError::new(format!(
        "True-peak limiting did not reach {ceiling_dbtp:+.1} dBTP in {MAX_PASSES} passes (still {final_db:+.2} dBTP). \
         The input likely has extreme isolated spikes; inspect it with `audio-enhance analyze`."
    )))
}

// SciPy firwin(81, 0.25, window=("kaiser", 5.0)) scaled to unit DC gain, times 4.
fn interpolation_taps() -> Vec<f64> {
    let count = 2 * HALF_LENGTH + 1;
    let center = HALF_LENGTH as f64;
    let cutoff = 1.0 / OVERSAMPLE as f64;
    let raw: Vec<f64> = (0..count)
        .map(|n| {
            let m = n as f64 - center;
            let sinc = if m == 0.0 {
                1.0
            } else {
                (std::f64::consts::PI * cutoff * m).sin() / (std::f64::consts::PI * cutoff * m)
            };
            let window = bessel_i0(KAISER_BETA * (1.0 - (m / center).powi(2)).sqrt())
                / bessel_i0(KAISER_BETA);
            cutoff * sinc * window
        })
        .collect();
    let sum: f64 = raw.iter().sum();
    raw.iter()
        .map(|tap| tap / sum * OVERSAMPLE as f64)
        .collect()
}

fn bessel_i0(x: f64) -> f64 {
    let (mut sum, mut term, mut k) = (1.0, 1.0, 1.0);
    while term > 1e-17 * sum {
        term *= (x / (2.0 * k)).powi(2);
        sum += term;
        k += 1.0;
    }
    sum
}

// Maximum over [i - radius, i + radius]; outside the signal counts as 0 (SciPy's
// maximum_filter1d with mode="constant").
fn window_maximum(values: &[f64], radius: usize) -> Vec<f64> {
    let mut output = Vec::with_capacity(values.len());
    let mut candidates: VecDeque<usize> = VecDeque::new();
    let mut next = 0;
    for index in 0..values.len() {
        while next < values.len() && next <= index + radius {
            while candidates
                .back()
                .is_some_and(|&back| values[back] <= values[next])
            {
                candidates.pop_back();
            }
            candidates.push_back(next);
            next += 1;
        }
        while candidates
            .front()
            .is_some_and(|&front| front + radius < index)
        {
            candidates.pop_front();
        }
        output.push(values[candidates[0]].max(0.0));
    }
    output
}

// Mean over [i - radius, i + radius], edges repeated (uniform_filter1d, mode="nearest").
fn window_mean(values: &[f64], radius: usize) -> Vec<f64> {
    let length = values.len() as isize;
    let at = |index: isize| values[index.clamp(0, length - 1) as usize];
    let width = (2 * radius + 1) as f64;
    let radius = radius as isize;
    let mut sum: f64 = (-radius..=radius).map(at).sum();
    let mut output = Vec::with_capacity(values.len());
    for index in 0..length {
        output.push(sum / width);
        sum += at(index + radius + 1) - at(index - radius);
    }
    output
}
