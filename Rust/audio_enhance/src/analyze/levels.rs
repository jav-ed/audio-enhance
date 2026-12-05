//! Loudness range and pause floor: how even the level is, and how far the pauses
//! between phrases sit below the speech. Ports of the Python `analysis/loudness.py`
//! and `analysis/pauses.py` (in git history), with NumPy's linear percentiles.

use voice_dsp::loudness::k_weighted;

use crate::error::{Error, Result};

// EBU Tech 3342: 3 s short-term windows; a 1 s hop is enough for a speech recording.
const SHORT_TERM_SECONDS: f64 = 3.0;
const HOP_SECONDS: f64 = 1.0;
const ABSOLUTE_GATE_LUFS: f64 = -70.0;
const RELATIVE_GATE_LU: f64 = -20.0;

const PAUSE_WINDOW_SECONDS: f64 = 0.4;
const PAUSE_HOP_SECONDS: f64 = 0.1;
// The quietest 5 % of windows stand for the pauses, the median for the speech.
const PAUSE_PERCENTILE: f64 = 5.0;
const MINIMUM_PAUSE_WINDOWS: usize = 20;

/// LRA-style spread: 95th minus 10th percentile of gated short-term loudness.
pub fn loudness_range_lu(samples: &[f64], sample_rate: f64) -> Result<f64> {
    let window = (SHORT_TERM_SECONDS * sample_rate) as usize;
    let hop = (HOP_SECONDS * sample_rate) as usize;
    if samples.len() < window + 2 * hop {
        return Err(Error::new(format!(
            "Could not measure loudness range: needs at least {:.0} s of audio, got {:.1} s.",
            SHORT_TERM_SECONDS + 2.0 * HOP_SECONDS,
            samples.len() as f64 / sample_rate
        )));
    }
    let weighted = k_weighted(samples, sample_rate);
    let short_term: Vec<f64> = (0..=weighted.len() - window)
        .step_by(hop)
        .map(|start| {
            let power = weighted[start..start + window]
                .iter()
                .map(|x| x * x)
                .sum::<f64>()
                / window as f64;
            -0.691 + 10.0 * (power + 1e-20).log10()
        })
        .collect();
    let gated: Vec<f64> = short_term
        .into_iter()
        .filter(|&value| value > ABSOLUTE_GATE_LUFS)
        .collect();
    if gated.is_empty() {
        return Err(Error::new(
            "Could not measure loudness range: every window is below -70 LUFS.",
        ));
    }
    let mean_power = gated
        .iter()
        .map(|value| 10f64.powf(value / 10.0))
        .sum::<f64>()
        / gated.len() as f64;
    let relative_gate = 10.0 * mean_power.log10() + RELATIVE_GATE_LU;
    let mut gated: Vec<f64> = gated
        .into_iter()
        .filter(|&value| value > relative_gate)
        .collect();
    Ok(percentile(&mut gated, 95.0) - percentile(&mut gated, 10.0))
}

/// Pause level minus speech level in dB; more negative means cleaner pauses.
pub fn pause_floor_db(samples: &[f64], sample_rate: f64) -> Result<f64> {
    let window = (PAUSE_WINDOW_SECONDS * sample_rate) as usize;
    let hop = (PAUSE_HOP_SECONDS * sample_rate) as usize;
    let count = if samples.len() >= window {
        (samples.len() - window) / hop + 1
    } else {
        0
    };
    if count < MINIMUM_PAUSE_WINDOWS {
        return Err(Error::new(format!(
            "Could not measure the pause floor: {:.1} s of audio gives {count} windows, at least \
             {MINIMUM_PAUSE_WINDOWS} are needed.",
            samples.len() as f64 / sample_rate
        )));
    }
    let mut rms_db: Vec<f64> = (0..count)
        .map(|index| {
            let slice = &samples[index * hop..index * hop + window];
            let rms = (slice.iter().map(|x| x * x).sum::<f64>() / window as f64).sqrt();
            20.0 * (rms + 1e-12).log10()
        })
        .collect();
    Ok(percentile(&mut rms_db, PAUSE_PERCENTILE) - percentile(&mut rms_db, 50.0))
}

/// NumPy's default ("linear") percentile. Sorts `values` in place.
pub fn percentile(values: &mut [f64], percent: f64) -> f64 {
    values.sort_by(f64::total_cmp);
    let position = percent / 100.0 * (values.len() - 1) as f64;
    let lower = position.floor() as usize;
    let upper = (lower + 1).min(values.len() - 1);
    values[lower] + (values[upper] - values[lower]) * (position - lower as f64)
}
