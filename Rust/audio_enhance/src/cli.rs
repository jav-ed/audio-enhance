//! Arguments, help, completions and man pages. Help text is the user's manual: keep
//! it in step with the docs (`Project_Manag/Docs/Setup/local_Setup.md`).

use std::path::{Path, PathBuf};

use clap::{Args, CommandFactory, Parser, Subcommand};

use crate::error::{Error, Result};

pub const NAME: &str = "audio-enhance";

const PROCESSING_HELP: &str = "\
The voice chain sets one working level (-23 LUFS). With --denoise it removes
background noise with DPDFNet-8 (up to 18 dB) and restores the voice's tone.
--fast uses DPDFNet-2. Both modes cut rumble at 70 Hz. With --denoise the tool
then lowers pauses by up to 10 dB. Gentle compression, de-essing, presence and
air follow. Delivery targets -16 LUFS with a -1 dBTP true-peak ceiling.
Choose --denoise or --no-denoise. One is required.";

const VIDEO_HELP: &str = "\
Video frames are copied without re-encoding. VFR (variable frame rate) input is
written as MKV; CFR input keeps its container. The enhanced audio is encoded with
the source's codec at the source's bit rate.";

const EXAMPLES: &str = "\
Examples:
  audio-enhance ./voice.wav --denoise
  audio-enhance ./0.mp4 --no-denoise
  audio-enhance video ./Videos --denoise
  audio-enhance audio ./Recordings --denoise --output ./Done
  audio-enhance analyze 1_Edit/voice.wav --reference voice.wav
  cp 1_Edit/voice.wav voice-clean.wav
  audio-enhance compare voice-clean.wav --reference voice.wav --out Compare

Relative paths use your current directory. Output defaults to 1_Edit beside the
input file or inside the input folder. Sources are kept unless --delete-source
is given.";

#[derive(Parser)]
#[command(
    name = NAME,
    version,
    about = "Enhance speech in WAV recordings and videos.",
    long_about = format!(
        "Enhance speech in WAV recordings and videos.\n\n\
         Pass one file to pick the mode from its extension. For a folder, choose\n\
         `audio` (WAV files) or `video` (supported videos); only files directly inside\n\
         it are processed.\n\n{PROCESSING_HELP}\n\n{VIDEO_HELP}"
    ),
    after_long_help = EXAMPLES,
    args_conflicts_with_subcommands = true,
    subcommand_negates_reqs = true,
    override_usage = "audio-enhance FILE (--denoise | --no-denoise) [OPTIONS]\n       \
                      audio-enhance <audio|video> INPUT (--denoise | --no-denoise) [OPTIONS]\n       \
                      audio-enhance analyze FILE... [--reference ORIGINAL]\n       \
                      audio-enhance compare FILE... --out FOLDER [--reference ORIGINAL]"
)]
pub struct Cli {
    #[command(subcommand)]
    pub command: Option<Command>,

    #[command(flatten)]
    pub enhance: EnhanceArgs,
}

#[derive(Subcommand)]
pub enum Command {
    /// Enhance one WAV file or the WAV files directly inside a folder.
    #[command(long_about = format!(
        "Enhance one WAV file or the WAV files directly inside a folder; subfolders are\n\
         skipped.\n\n{PROCESSING_HELP}"
    ))]
    Audio(EnhanceArgs),

    /// Enhance one video or the supported videos directly inside a folder.
    #[command(long_about = format!(
        "Enhance one video or the videos directly inside a folder; subfolders are\n\
         skipped. Supported: {}.\n\n{PROCESSING_HELP}\n\n{VIDEO_HELP}",
        crate::media::VIDEO_EXTENSIONS.join(", ")
    ))]
    Video(EnhanceArgs),

    /// Measure files against the voice goal without changing them.
    #[command(long_about = crate::analyze::LONG_ABOUT, after_long_help = crate::analyze::EXAMPLES)]
    Analyze(crate::analyze::AnalyzeArgs),

    /// Build a listening page that compares versions of one recording.
    #[command(long_about = crate::compare::LONG_ABOUT, after_long_help = crate::compare::EXAMPLES)]
    Compare(crate::compare::CompareArgs),

    /// Print a shell completion script, e.g. `audio-enhance completions zsh`.
    Completions {
        #[arg(value_enum)]
        shell: clap_complete::Shell,
    },

    /// Print each model's file name, SHA-256 and download URL, tab-separated (used by
    /// install.sh, so the checksums live in one place).
    #[command(hide = true)]
    Models,

    /// Write the man pages into a folder (used by install.sh).
    #[command(hide = true)]
    Man {
        #[arg(long, value_name = "FOLDER")]
        out: PathBuf,
    },
}

#[derive(Args)]
pub struct EnhanceArgs {
    /// Input file, or with `audio`/`video` a folder; relative to your current directory.
    #[arg(value_name = "INPUT", required = true)]
    pub input: Option<PathBuf>,

    #[command(flatten)]
    pub denoising: Denoising,

    /// Output folder. Defaults to 1_Edit beside the input file or inside the input folder.
    #[arg(long, value_name = "FOLDER")]
    pub output: Option<PathBuf>,

    /// With --denoise: DPDFNet-2 instead of DPDFNet-8, about 3 times faster, removes a
    /// little less noise.
    // `conflicts_with` and not `requires = "denoise"`: clap counts a flag's default
    // `false` as present for `requires`, so that let `--fast --no-denoise` through.
    #[arg(long, conflicts_with = "no_denoise")]
    pub fast: bool,

    /// Delete each source after its output is written (default: keep sources).
    #[arg(long)]
    pub delete_source: bool,

    /// Delivery loudness in LUFS, e.g. -14 for a louder platform [default: -16].
    #[arg(long, value_name = "LUFS", allow_negative_numbers = true)]
    pub target_lufs: Option<f64>,

    /// DPDFNet model file [default: the one install.sh placed in
    /// $XDG_DATA_HOME/audio-enhance/models]. Its SHA-256 is checked.
    #[arg(long, value_name = "FILE", conflicts_with = "no_denoise")]
    pub model: Option<PathBuf>,
}

#[derive(Args)]
#[group(required = true, multiple = false)]
pub struct Denoising {
    /// Also remove background noise with DPDFNet-8, then restore tone and lower pauses.
    #[arg(long)]
    pub denoise: bool,

    /// Skip noise removal; all other processing still runs.
    #[arg(long)]
    pub no_denoise: bool,
}

/// One page per command: audio-enhance.1, audio-enhance-analyze.1, ...
pub fn write_man_pages(out: &Path) -> Result<()> {
    std::fs::create_dir_all(out).map_err(|error| {
        Error::new(format!(
            "Could not create man page folder '{}': {error}",
            out.display()
        ))
    })?;
    clap_mangen::generate_to(Cli::command(), out).map_err(|error| {
        Error::new(format!(
            "Could not write man pages into '{}': {error}",
            out.display()
        ))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn parses(arguments: &[&str]) -> bool {
        Cli::try_parse_from([NAME].iter().chain(arguments)).is_ok()
    }

    // clap's `requires = "denoise"` let `--fast --no-denoise` through (a SetTrue flag's
    // default counts as present); this guards the replacement rule.
    #[test]
    fn denoise_choice_is_required_and_fast_needs_denoise() {
        assert!(parses(&["a.wav", "--denoise", "--fast"]));
        assert!(parses(&["audio", "dir", "--no-denoise"]));
        assert!(!parses(&["a.wav"]));
        assert!(!parses(&["a.wav", "--denoise", "--no-denoise"]));
        assert!(!parses(&["a.wav", "--no-denoise", "--fast"]));
        assert!(!parses(&["a.wav", "--no-denoise", "--model", "m.onnx"]));
        assert!(parses(&["analyze", "a.wav", "--target-lufs", "-14"]));
    }
}
