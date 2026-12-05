//! Measure a signal and check it against the voice-workflow goal (success criteria 1
//! to 5 of `Project_Manag/Docs/Investigation/Voice_Workflow/goal.md`).

use serde::Serialize;
use serde_json::{json, Map, Value};
use voice_dsp::{loudness, true_peak};

use super::levels::{loudness_range_lu, pause_floor_db};
use super::spectrum::band_balance_db;
use crate::error::Result;

// Band changes below this are measurement noise and count as unchanged (goal.md).
const BAND_TOLERANCE_DB: f64 = 0.5;

#[derive(Serialize)]
pub struct Measurement {
    pub lufs: f64,
    pub true_peak_dbtp: f64,
    pub loudness_range_lu: f64,
    pub pause_floor_db: f64,
    /// Band level relative to the 300-1200 Hz core, in `spectrum::BANDS` order.
    #[serde(serialize_with = "bands_as_object")]
    pub bands_db: Vec<(&'static str, f64)>,
}

/// The delivery target and pass bars; the defaults are goal.md's.
#[derive(Serialize)]
pub struct Goal {
    pub lufs: f64,
    pub lufs_tolerance: f64,
    pub ceiling_dbtp: f64,
    pub max_loudness_range_lu: f64,
    pub max_pause_floor_db: f64,
    pub max_body_loss_db: f64,
}

impl Goal {
    pub fn new(lufs: f64, ceiling_dbtp: f64) -> Self {
        Self {
            lufs,
            lufs_tolerance: 0.5,
            ceiling_dbtp,
            max_loudness_range_lu: 8.0,
            max_pause_floor_db: -45.0,
            max_body_loss_db: 3.0,
        }
    }
}

#[derive(Serialize)]
pub struct Check {
    pub criterion: &'static str,
    pub name: &'static str,
    pub passed: bool,
    pub detail: String,
}

pub fn measure(samples: &[f64], sample_rate: f64) -> Result<Measurement> {
    Ok(Measurement {
        lufs: loudness::integrated_lufs(samples, sample_rate)?,
        true_peak_dbtp: true_peak::true_peak_db(samples)?,
        loudness_range_lu: loudness_range_lu(samples, sample_rate)?,
        pause_floor_db: pause_floor_db(samples, sample_rate)?,
        bands_db: band_balance_db(samples, sample_rate)?,
    })
}

pub fn band(bands: &[(&'static str, f64)], name: &str) -> f64 {
    bands
        .iter()
        .find(|(band, _)| *band == name)
        .map(|(_, value)| *value)
        .unwrap_or_else(|| panic!("Band '{name}' is not in spectrum::BANDS."))
}

pub fn band_changes_db(
    measurement: &Measurement,
    reference: &Measurement,
) -> Vec<(&'static str, f64)> {
    measurement
        .bands_db
        .iter()
        .map(|&(name, value)| (name, value - band(&reference.bands_db, name)))
        .collect()
}

/// Criteria 1 to 5; 2, 3a and 3b need the original as reference. Criterion 6 (does the
/// owner want to listen) is a listening test and never passes here.
pub fn check_goal(
    measurement: &Measurement,
    reference: Option<&Measurement>,
    goal: &Goal,
) -> Vec<Check> {
    let check = |criterion, name, passed, detail| Check {
        criterion,
        name,
        passed,
        detail,
    };
    let mut checks = vec![
        check(
            "1",
            "clean pauses",
            measurement.pause_floor_db <= goal.max_pause_floor_db,
            format!(
                "{:+.1} dB, needs <= {:+.1}",
                measurement.pause_floor_db, goal.max_pause_floor_db
            ),
        ),
        check(
            "4",
            "even level",
            measurement.loudness_range_lu <= goal.max_loudness_range_lu,
            format!(
                "{:.1} LU, needs <= {:.1}",
                measurement.loudness_range_lu, goal.max_loudness_range_lu
            ),
        ),
        check(
            "5a",
            "loudness",
            (measurement.lufs - goal.lufs).abs() <= goal.lufs_tolerance,
            format!(
                "{:.1} LUFS, needs {:.1} +/- {}",
                measurement.lufs, goal.lufs, goal.lufs_tolerance
            ),
        ),
        check(
            "5b",
            "no clipping",
            measurement.true_peak_dbtp <= goal.ceiling_dbtp,
            format!(
                "{:+.2} dBTP, needs <= {:+.1}",
                measurement.true_peak_dbtp, goal.ceiling_dbtp
            ),
        ),
    ];
    let Some(reference) = reference else {
        return checks;
    };
    let change = band_changes_db(measurement, reference);
    let (body, presence, sibilance) = (
        band(&change, "body"),
        band(&change, "presence"),
        band(&change, "sibilance"),
    );
    let presence_boost = presence.max(0.0);
    checks.splice(1..1, [
        check("2", "warmth kept", body >= -goal.max_body_loss_db,
              format!("body {body:+.1} dB, needs >= {:+.1}", -goal.max_body_loss_db)),
        check("3a", "clarity", presence > BAND_TOLERANCE_DB,
              format!("presence {presence:+.1} dB, needs > {BAND_TOLERANCE_DB:+.1}")),
        check("3b", "no harsh sibilance", sibilance <= presence_boost + BAND_TOLERANCE_DB,
              format!("sibilance {sibilance:+.1} dB, needs <= presence boost {presence_boost:+.1} + {BAND_TOLERANCE_DB}")),
    ]);
    checks
}

/// The JSON shape of `analyze --json` and of `comparison.json`, as in the Python CLI.
pub fn as_json(measurement: &Measurement, reference: Option<&Measurement>, goal: &Goal) -> Value {
    let mut result = Map::new();
    result.insert("measurement".into(), json!(measurement));
    if let Some(reference) = reference {
        result.insert(
            "band_changes_db".into(),
            bands_json(&band_changes_db(measurement, reference)),
        );
    }
    result.insert(
        "checks".into(),
        json!(check_goal(measurement, reference, goal)),
    );
    Value::Object(result)
}

pub fn bands_json(bands: &[(&'static str, f64)]) -> Value {
    Value::Object(
        bands
            .iter()
            .map(|&(name, value)| (name.to_string(), json!(value)))
            .collect(),
    )
}

fn bands_as_object<S: serde::Serializer>(
    bands: &[(&'static str, f64)],
    serializer: S,
) -> std::result::Result<S::Ok, S::Error> {
    bands_json(bands).serialize(serializer)
}
