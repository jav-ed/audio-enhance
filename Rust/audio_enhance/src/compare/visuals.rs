//! What the comparison page draws and plays: the waveform envelope, the loudness over
//! time, and one shared listening level, so "louder sounds better" stays out of the
//! verdict.

use voice_dsp::loudness::k_weighted;

use crate::analyze::report::Measurement;
use crate::error::{Error, Result};

// One point per horizontal pixel of a wide screen; the page scales it to its width.
const POINTS: usize = 1600;
// Momentary loudness (EBU R128): fast enough to show single words and the pauses.
const MOMENTARY_SECONDS: f64 = 0.4;
const FLOOR_LUFS: f64 = -70.0;
const LISTEN_LUFS: f64 = -20.0;
// Copies keep this true-peak headroom, so no copy clips in the browser's decoder.
const LISTEN_CEILING_DBTP: f64 = -1.0;

/// -20 LUFS, lower only if a copy would exceed -1 dBTP; all copies share it.
pub fn matched_level_lufs(measurements: &[&Measurement]) -> f64 {
    measurements
        .iter()
        .map(|m| m.lufs + (LISTEN_CEILING_DBTP - m.true_peak_dbtp))
        .fold(LISTEN_LUFS, f64::min)
}

pub fn matched_copy(samples: &[f64], measurement: &Measurement, level_lufs: f64) -> Vec<f64> {
    let gain = 10f64.powf((level_lufs - measurement.lufs) / 20.0);
    samples.iter().map(|x| x * gain).collect()
}

/// Lowest and highest sample in each of POINTS equal slices, rounded to 4 decimals.
pub fn waveform_envelope(samples: &[f64]) -> Result<(Vec<f64>, Vec<f64>)> {
    let edges = slice_edges(samples.len())?;
    let round = |x: f64| (x * 1e4).round() / 1e4;
    Ok(edges
        .windows(2)
        .map(|edge| {
            let slice = &samples[edge[0]..edge[1]];
            let low = slice.iter().copied().fold(f64::INFINITY, f64::min);
            let high = slice.iter().copied().fold(f64::NEG_INFINITY, f64::max);
            (round(low), round(high))
        })
        .unzip())
}

/// Momentary loudness in LUFS at the centre of each slice, floored at -70 LUFS.
pub fn loudness_curve(samples: &[f64], sample_rate: f64) -> Result<Vec<f64>> {
    let edges = slice_edges(samples.len())?;
    // A running sum makes each 400 ms window mean O(1).
    let mut running = vec![0.0];
    for x in k_weighted(samples, sample_rate) {
        running.push(running[running.len() - 1] + x * x);
    }
    let half = (MOMENTARY_SECONDS * sample_rate) as usize / 2;
    Ok(edges
        .windows(2)
        .map(|edge| {
            let centre = (edge[0] + edge[1]) / 2;
            let (start, end) = (
                centre.saturating_sub(half),
                (centre + half).min(samples.len()),
            );
            let mean = (running[end] - running[start]) / (end - start).max(1) as f64;
            let lufs = (-0.691 + 10.0 * (mean + 1e-20).log10()).max(FLOOR_LUFS);
            (lufs * 10.0).round() / 10.0
        })
        .collect())
}

fn slice_edges(length: usize) -> Result<Vec<usize>> {
    if length < POINTS {
        return Err(Error::new(format!(
            "Cannot draw {POINTS} waveform points from {length} samples; the file is too short."
        )));
    }
    // np.linspace(0, length, POINTS + 1).astype(int64)
    Ok((0..=POINTS)
        .map(|i| (i as f64 * length as f64 / POINTS as f64) as usize)
        .collect())
}
