//! Measure, match and draw each version, then write index.html, listen/*.wav and
//! comparison.json into the output folder.

use std::path::{Path, PathBuf};

use serde_json::{json, Value};

use super::visuals::{loudness_curve, matched_copy, matched_level_lufs, waveform_envelope};
use crate::analyze::report::{as_json, measure, Goal};
use crate::error::{Error, Result};
use crate::media::{signal, wav};

// Written into every comparison folder; --replace only ever clears a folder that has it.
const MARKER: &str = "comparison.json";
const LISTEN_DIR: &str = "listen";
// Keys 1 to 9 select a version on the page.
const MAX_VERSIONS: usize = 9;
const TEMPLATE: &str = include_str!("page.html");
const DATA_MARKER: &str = "/*__COMPARISON_DATA__*/null";
const TITLE_MARKER: &str = "__COMPARISON_TITLE__";

pub struct Version {
    pub path: PathBuf,
    pub name: String,
    pub description: String,
}

pub fn build_comparison(
    versions: Vec<Version>,
    reference: Option<Version>,
    out: &Path,
    title: &str,
    goal: &Goal,
    replace: bool,
) -> Result<PathBuf> {
    let has_reference = reference.is_some();
    let everything: Vec<Version> = reference.into_iter().chain(versions).collect();
    require_valid(&everything)?;
    prepare_output(out, replace)?;

    let mut signals = Vec::new();
    let mut measurements = Vec::new();
    for version in &everything {
        let audio = signal::load(&version.path, None)?;
        let samples: Vec<f64> = audio.samples.iter().map(|&x| x as f64).collect();
        let measurement = measure(&samples, audio.sample_rate as f64)
            .map_err(|error| Error::new(format!("{}: {error}", version.path.display())))?;
        signals.push((samples, audio.sample_rate));
        measurements.push(measurement);
    }
    let level = matched_level_lufs(&measurements.iter().collect::<Vec<_>>());
    let reference_measurement = has_reference.then(|| &measurements[0]);

    let mut entries = Vec::new();
    for (index, ((version, (samples, rate)), measurement)) in everything
        .iter()
        .zip(&signals)
        .zip(&measurements)
        .enumerate()
    {
        let copy = matched_copy(samples, measurement, level);
        let listen_file = format!("{LISTEN_DIR}/{:02}_{}.wav", index + 1, slug(&version.name)?);
        wav::write_pcm16(&out.join(&listen_file), &copy, *rate)?;
        let (lows, highs) = waveform_envelope(&copy)?;
        entries.push(json!({
            "name": version.name,
            "description": version.description,
            "source": crate::media::discovery::absolute(&version.path)?.display().to_string(),
            "file": listen_file,
            "duration_seconds": copy.len() as f64 / *rate as f64,
            "is_reference": has_reference && index == 0,
            "analysis": as_json(measurement, reference_measurement, goal),
            "waveform": {"low": lows, "high": highs},
            "loudness_lufs": loudness_curve(&copy, *rate as f64)?,
        }));
    }
    let data = json!({
        "title": title,
        "created": chrono::Local::now().date_naive().to_string(),
        "listen_lufs": (level * 10.0).round() / 10.0,
        "goal": goal,
        "reference": has_reference.then(|| everything[0].name.clone()),
        "entries": entries,
    });
    let pretty =
        serde_json::to_string_pretty(&data).map_err(|error| Error::new(error.to_string()))?;
    write_text(&out.join(MARKER), &pretty)?;
    let page = out.join("index.html");
    write_text(&page, &render_page(&data, title)?)?;
    Ok(page)
}

fn render_page(data: &Value, title: &str) -> Result<String> {
    for marker in [DATA_MARKER, TITLE_MARKER] {
        if !TEMPLATE.contains(marker) {
            return Err(Error::new(format!(
                "page.html lost its placeholder '{marker}'; the template and build.rs disagree."
            )));
        }
    }
    // The data sits inside a <script>; "</" would let a file name close the tag early.
    let payload = serde_json::to_string(data)
        .map_err(|error| Error::new(error.to_string()))?
        .replace("</", "<\\/");
    Ok(TEMPLATE
        .replace(TITLE_MARKER, &escape_html(title))
        .replace(DATA_MARKER, &payload))
}

fn require_valid(everything: &[Version]) -> Result<()> {
    if !(2..=MAX_VERSIONS).contains(&everything.len()) {
        return Err(Error::new(format!(
            "A comparison needs 2 to {MAX_VERSIONS} versions (the reference counts), got {}.",
            everything.len()
        )));
    }
    let mut names: Vec<&str> = everything
        .iter()
        .map(|version| version.name.as_str())
        .collect();
    names.sort();
    let mut repeated: Vec<&str> = names
        .windows(2)
        .filter(|pair| pair[0] == pair[1])
        .map(|pair| pair[0])
        .collect();
    repeated.dedup();
    if !repeated.is_empty() {
        return Err(Error::new(format!(
            "Version names must be unique, repeated: {}. Rename the files or the versions.",
            repeated.join(", ")
        )));
    }
    Ok(())
}

fn prepare_output(out: &Path, replace: bool) -> Result<()> {
    let fail =
        |error: std::io::Error| Error::new(format!("Cannot prepare '{}': {error}", out.display()));
    if !out.exists() {
        return std::fs::create_dir_all(out).map_err(fail);
    }
    if !out.is_dir() {
        return Err(Error::new(format!(
            "Comparison output '{}' exists and is not a folder.",
            out.display()
        )));
    }
    if std::fs::read_dir(out).map_err(fail)?.next().is_none() {
        return Ok(());
    }
    if !out.join(MARKER).exists() {
        return Err(Error::new(format!(
            "Refusing to write into '{}': it holds other files and no {MARKER}. Choose a new or empty folder.",
            out.display()
        )));
    }
    if !replace {
        return Err(Error::new(format!(
            "'{}' already holds a comparison. Pass --replace to rebuild it, or choose another folder.",
            out.display()
        )));
    }
    // Remove only what an earlier build wrote; anything else in the folder stays.
    let listen = out.join(LISTEN_DIR);
    if listen.exists() {
        std::fs::remove_dir_all(&listen).map_err(fail)?;
    }
    for name in [MARKER, "index.html"] {
        let path = out.join(name);
        if path.exists() {
            std::fs::remove_file(path).map_err(fail)?;
        }
    }
    Ok(())
}

fn write_text(path: &Path, text: &str) -> Result<()> {
    std::fs::write(path, text)
        .map_err(|error| Error::new(format!("Could not write '{}': {error}", path.display())))
}

fn slug(name: &str) -> Result<String> {
    let mut slug = String::new();
    for character in name.chars() {
        match character.is_ascii_alphanumeric() {
            true => slug.push(character.to_ascii_lowercase()),
            false if !slug.ends_with('_') => slug.push('_'),
            false => {}
        }
    }
    let slug = slug.trim_matches('_').to_string();
    if slug.is_empty() {
        return Err(Error::new(format!(
            "Version name '{name}' has no letters or digits to name its file by."
        )));
    }
    Ok(slug)
}

fn escape_html(text: &str) -> String {
    text.replace('&', "&amp;")
        .replace('<', "&lt;")
        .replace('>', "&gt;")
        .replace('"', "&quot;")
        .replace('\'', "&#x27;")
}
