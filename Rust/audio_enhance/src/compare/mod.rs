//! `audio-enhance compare`: a self-contained listening page for several versions of
//! one recording: loudness-matched copies, waveforms, loudness over time and the goal
//! scorecard. It opens from disk without a server or network.

mod build;
mod visuals;

use std::collections::BTreeMap;
use std::path::PathBuf;

use clap::Args;

use crate::analyze::GoalArgs;
use crate::error::{Error, Result};
use build::{build_comparison, Version};

pub const LONG_ABOUT: &str = "Write a listening page that compares versions of one recording: one player that\n\
                  switches versions at the same moment, blind mode, the waveform and loudness over\n\
                  time of each version, and the goal scorecard from `audio-enhance analyze`.\n\
                  Every version plays at the same loudness. Open OUT/index.html in a browser.";
pub const EXAMPLES: &str = "Examples:\n  cp 1_Edit/voice.wav voice-clean.wav\n  \
                       audio-enhance compare voice-clean.wav --reference voice.wav --out Compare\n  \
                       audio-enhance compare a.wav b.wav --reference voice.wav --out Compare --replace \\\n    \
                       --describe 'a=Default chain' --describe 'b=Brighter EQ'";

#[derive(Args)]
pub struct CompareArgs {
    /// Versions to compare (WAV or video).
    #[arg(required = true, value_name = "FILE")]
    pub files: Vec<PathBuf>,

    /// The original; shown first and used for band changes.
    #[arg(long, value_name = "ORIGINAL")]
    pub reference: Option<PathBuf>,

    /// New or empty folder for the page.
    #[arg(long, value_name = "FOLDER")]
    pub out: PathBuf,

    /// Page title.
    #[arg(long, default_value = "Audio comparison")]
    pub title: String,

    /// A line shown under a version; NAME is the file name without extension.
    #[arg(long, value_name = "NAME=TEXT")]
    pub describe: Vec<String>,

    /// Rebuild a folder that already holds a comparison.
    #[arg(long)]
    pub replace: bool,

    #[command(flatten)]
    pub goal: GoalArgs,
}

pub fn run(arguments: CompareArgs) -> Result<()> {
    let mut descriptions = parse_descriptions(&arguments.describe)?;
    let mut version = |path: &PathBuf| {
        let name = path
            .file_stem()
            .unwrap_or_default()
            .to_string_lossy()
            .to_string();
        let description = descriptions.remove(&name).unwrap_or_default();
        Version {
            path: path.clone(),
            name,
            description,
        }
    };
    let reference = arguments.reference.as_ref().map(&mut version);
    let versions: Vec<Version> = arguments.files.iter().map(&mut version).collect();
    if !descriptions.is_empty() {
        return Err(Error::new(format!(
            "--describe names no given file: {}. Use the file name without its extension.",
            descriptions.into_keys().collect::<Vec<_>>().join(", ")
        )));
    }
    let page = build_comparison(
        versions,
        reference,
        &arguments.out,
        &arguments.title,
        &arguments.goal.goal(),
        arguments.replace,
    )?;
    println!("comparison: {}", page.display());
    Ok(())
}

fn parse_descriptions(items: &[String]) -> Result<BTreeMap<String, String>> {
    items
        .iter()
        .map(|item| match item.split_once('=') {
            Some((name, text)) if !name.is_empty() => Ok((name.to_string(), text.to_string())),
            _ => Err(Error::new(format!(
                "--describe expects NAME=TEXT, got '{item}'."
            ))),
        })
        .collect()
}
