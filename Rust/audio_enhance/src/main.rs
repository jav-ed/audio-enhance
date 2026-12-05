//! `audio-enhance`: the voice chain for WAV recordings and videos, plus `analyze` and
//! `compare` to measure and listen to the results. Replaces the Python CLI of the
//! same name (2026-12-05); the chain itself lives in the `voice_dsp` library.

mod analyze;
mod cli;
mod compare;
mod enhance;
mod error;
mod media;
mod model;

use std::process::ExitCode;

use clap::{CommandFactory, Parser};

use cli::{Cli, Command};
use error::Result;
use voice_dsp::denoise::Model;

fn main() -> ExitCode {
    let cli = Cli::parse();
    match run(cli) {
        Ok(()) => ExitCode::SUCCESS,
        Err(error) => {
            eprintln!("error: {error}");
            ExitCode::FAILURE
        }
    }
}

fn run(cli: Cli) -> Result<()> {
    match cli.command {
        // Without a subcommand the input is one file whose extension picks the mode.
        None => enhance::run(None, cli.enhance),
        Some(Command::Audio(arguments)) => enhance::run(Some(media::Kind::Audio), arguments),
        Some(Command::Video(arguments)) => enhance::run(Some(media::Kind::Video), arguments),
        Some(Command::Analyze(arguments)) => analyze::run(arguments),
        Some(Command::Compare(arguments)) => compare::run(arguments),
        Some(Command::Completions { shell }) => {
            clap_complete::generate(
                shell,
                &mut Cli::command(),
                cli::NAME,
                &mut std::io::stdout(),
            );
            Ok(())
        }
        Some(Command::Models) => {
            for model in [Model::Dpdfnet8, Model::Dpdfnet2] {
                println!("{}\t{}\t{}", model.file_name(), model.sha256(), model.url());
            }
            Ok(())
        }
        Some(Command::Man { out }) => cli::write_man_pages(&out),
    }
}
