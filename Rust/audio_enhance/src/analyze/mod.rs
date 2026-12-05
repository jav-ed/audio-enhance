//! `audio-enhance analyze`: measure files and check them against the voice-workflow
//! goal; never changes audio. `compare` reuses the measuring.

mod levels;
pub mod report;
pub mod spectrum;

use std::path::{Path, PathBuf};

use clap::Args;
use serde_json::json;

use crate::error::{Error, Result};
use crate::media::signal;
use report::{as_json, band_changes_db, check_goal, measure, Goal, Measurement};

const DEFAULT_LUFS: f64 = -16.0;
const DEFAULT_CEILING_DBTP: f64 = -1.0;

pub const LONG_ABOUT: &str =
    "Measure WAV or video files without changing them: integrated loudness, true peak,\n\
                  loudness range, pause floor and tonal balance (body, presence, sibilance, air).\n\
                  Each file is checked against the voice-workflow goal; the warmth, clarity and\n\
                  sibilance checks need --reference (the unprocessed original).";
pub const EXAMPLES: &str = "Examples:\n  audio-enhance analyze out.wav\n  \
                       audio-enhance analyze 1_Edit/*.wav --reference voice.wav\n  \
                       audio-enhance analyze out.wav --reference voice.wav --json";

#[derive(Args)]
pub struct AnalyzeArgs {
    /// WAV or video files to measure.
    #[arg(required = true, value_name = "FILE")]
    pub files: Vec<PathBuf>,

    /// The original, for band changes and the warmth, clarity and sibilance checks.
    #[arg(long, value_name = "ORIGINAL")]
    pub reference: Option<PathBuf>,

    /// Print one JSON document instead of a table.
    #[arg(long)]
    pub json: bool,

    #[command(flatten)]
    pub goal: GoalArgs,
}

#[derive(Args)]
pub struct GoalArgs {
    /// Delivery loudness the goal checks for.
    #[arg(long, value_name = "LUFS", default_value_t = DEFAULT_LUFS, allow_negative_numbers = true)]
    pub target_lufs: f64,

    /// True-peak ceiling the goal checks for.
    #[arg(long, value_name = "DBTP", default_value_t = DEFAULT_CEILING_DBTP, allow_negative_numbers = true)]
    pub ceiling_dbtp: f64,
}

impl GoalArgs {
    pub fn goal(&self) -> Goal {
        Goal::new(self.target_lufs, self.ceiling_dbtp)
    }
}

pub fn measure_file(path: &Path) -> Result<Measurement> {
    let audio = signal::load(path, None)?;
    let samples: Vec<f64> = audio.samples.iter().map(|&x| x as f64).collect();
    measure(&samples, audio.sample_rate as f64)
        .map_err(|error| Error::new(format!("{}: {error}", path.display())))
}

pub fn run(arguments: AnalyzeArgs) -> Result<()> {
    let goal = arguments.goal.goal();
    let reference = arguments
        .reference
        .as_deref()
        .map(measure_file)
        .transpose()?;
    let measurements: Vec<(PathBuf, Measurement)> = arguments
        .files
        .iter()
        .map(|path| Ok((path.clone(), measure_file(path)?)))
        .collect::<Result<_>>()?;

    if arguments.json {
        let files: serde_json::Map<String, serde_json::Value> = measurements
            .iter()
            .map(|(path, measurement)| {
                (
                    path.display().to_string(),
                    as_json(measurement, reference.as_ref(), &goal),
                )
            })
            .collect();
        let document = json!({
            "reference": arguments.reference.as_ref().map(|path| path.display().to_string()),
            "goal": goal,
            "files": files,
        });
        println!(
            "{}",
            serde_json::to_string_pretty(&document)
                .map_err(|error| Error::new(error.to_string()))?
        );
        return Ok(());
    }
    println!(
        "{}",
        table(
            &measurements,
            reference.as_ref(),
            &goal,
            arguments.reference.as_deref()
        )
    );
    Ok(())
}

fn table(
    measurements: &[(PathBuf, Measurement)],
    reference: Option<&Measurement>,
    goal: &Goal,
    reference_path: Option<&Path>,
) -> String {
    let band_note = match reference_path {
        Some(path) => format!("bands: change against the reference {}", path.display()),
        None => "bands: level relative to the 300-1200 Hz core (pass --reference for changes)"
            .to_string(),
    };
    let mut header = vec!["file", "LUFS", "dBTP", "LRA", "pause"];
    header.extend(spectrum::BANDS.iter().map(|band| band.0));
    header.push("goal");
    let mut rows: Vec<Vec<String>> = vec![header.iter().map(|cell| cell.to_string()).collect()];
    for (path, measurement) in measurements {
        let bands = match reference {
            Some(reference) => band_changes_db(measurement, reference),
            None => measurement.bands_db.clone(),
        };
        let failed: Vec<&str> = check_goal(measurement, reference, goal)
            .into_iter()
            .filter(|check| !check.passed)
            .map(|check| check.criterion)
            .collect();
        let mut row = vec![
            path.file_name()
                .unwrap_or_default()
                .to_string_lossy()
                .to_string(),
            format!("{:.1}", measurement.lufs),
            format!("{:+.2}", measurement.true_peak_dbtp),
            format!("{:.1}", measurement.loudness_range_lu),
            format!("{:+.1}", measurement.pause_floor_db),
        ];
        row.extend(bands.iter().map(|(_, value)| format!("{value:+.1}")));
        row.push(if failed.is_empty() {
            "passes".to_string()
        } else {
            format!("fails {}", failed.join(", "))
        });
        rows.push(row);
    }
    let columns = rows[0].len();
    let widths: Vec<usize> = (0..columns)
        .map(|column| rows.iter().map(|row| row[column].len()).max().unwrap_or(0))
        .collect();
    // File name and verdict align left, numbers right.
    let lines = rows.iter().map(|row| {
        row.iter()
            .enumerate()
            .map(
                |(column, cell)| match column == 0 || column == columns - 1 {
                    true => format!("{cell:<width$}", width = widths[column]),
                    false => format!("{cell:>width$}", width = widths[column]),
                },
            )
            .collect::<Vec<_>>()
            .join("  ")
            .trim_end()
            .to_string()
    });
    let legend = format!(
        "goal: 1 pauses <= {:+.0} dB, 2 body >= {:+.0} dB, 3a presence raised, 3b sibilance <= presence boost, \
         4 LRA <= {:.0} LU, 5a {:.1} +/- {} LUFS, 5b <= {:+.1} dBTP. Criterion 6 is your listening test.",
        goal.max_pause_floor_db, -goal.max_body_loss_db, goal.max_loudness_range_lu, goal.lufs, goal.lufs_tolerance, goal.ceiling_dbtp
    );
    [band_note, String::new()]
        .into_iter()
        .chain(lines)
        .chain([String::new(), legend])
        .collect::<Vec<_>>()
        .join("\n")
}
