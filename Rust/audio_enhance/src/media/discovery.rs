//! Strict file discovery and output-path checks, before any long processing starts.

use std::collections::HashSet;
use std::path::{Path, PathBuf};

use super::{AUDIO_EXTENSIONS, VIDEO_EXTENSIONS};
use crate::error::{Error, Result};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Kind {
    Audio,
    Video,
}

impl Kind {
    pub fn extensions(self) -> &'static [&'static str] {
        match self {
            Kind::Audio => &AUDIO_EXTENSIONS,
            Kind::Video => &VIDEO_EXTENSIONS,
        }
    }
}

pub fn absolute(path: &Path) -> Result<PathBuf> {
    std::path::absolute(path)
        .map_err(|error| Error::new(format!("Cannot resolve path '{}': {error}", path.display())))
}

pub fn extension(path: &Path) -> String {
    path.extension()
        .map(|value| value.to_string_lossy().to_lowercase())
        .unwrap_or_default()
}

/// Without `audio`/`video` the input must be one file; its extension picks the mode.
pub fn detect_kind(input: &Path) -> Result<Kind> {
    if input.is_dir() {
        return Err(Error::new(format!(
            "Folder input needs an explicit media type: '{}'. Use 'audio-enhance audio FOLDER' \
             for WAV files or 'audio-enhance video FOLDER' for videos, with --denoise or \
             --no-denoise. Subfolders are not scanned.",
            input.display()
        )));
    }
    if !input.is_file() {
        return Err(Error::new(format!(
            "Single-file mode needs an existing file: '{}'.",
            input.display()
        )));
    }
    let found = extension(input);
    if AUDIO_EXTENSIONS.contains(&found.as_str()) {
        return Ok(Kind::Audio);
    }
    if VIDEO_EXTENSIONS.contains(&found.as_str()) {
        return Ok(Kind::Video);
    }
    Err(unsupported(
        input,
        &[&AUDIO_EXTENSIONS[..], &VIDEO_EXTENSIONS[..]].concat(),
    ))
}

/// One file, or the matching files directly inside a folder, sorted by name.
pub fn discover(input: &Path, kind: Kind) -> Result<Vec<PathBuf>> {
    let extensions = kind.extensions();
    if input.is_file() {
        if !extensions.contains(&extension(input).as_str()) {
            return Err(unsupported(input, extensions));
        }
        return Ok(vec![input.to_path_buf()]);
    }
    if !input.is_dir() {
        return Err(Error::new(format!(
            "Input path does not exist or is neither a file nor a folder: '{}'.",
            input.display()
        )));
    }
    let entries = std::fs::read_dir(input)
        .map_err(|error| Error::new(format!("Cannot list '{}': {error}", input.display())))?;
    let mut files = Vec::new();
    for entry in entries {
        let path = entry
            .map_err(|error| Error::new(format!("Cannot list '{}': {error}", input.display())))?
            .path();
        if path.is_file() && extensions.contains(&extension(&path).as_str()) {
            files.push(path);
        }
    }
    files.sort();
    if files.is_empty() {
        return Err(Error::new(format!(
            "No supported files found directly inside '{}'. Accepted extensions: {}. \
             Subfolders are not scanned.",
            input.display(),
            extensions.join(", ")
        )));
    }
    Ok(files)
}

pub fn output_dir(input: &Path, configured: Option<&Path>) -> Result<PathBuf> {
    if let Some(path) = configured {
        return absolute(path);
    }
    let folder = if input.is_dir() {
        input
    } else {
        input.parent().unwrap_or(input)
    };
    Ok(folder.join("1_Edit"))
}

/// Fail before processing if two outputs collide, an output is a source, or exists.
pub fn require_free_outputs(sources: &[PathBuf], outputs: &[PathBuf]) -> Result<()> {
    let mut seen = HashSet::new();
    for output in outputs {
        if !seen.insert(output) {
            return Err(Error::new(format!(
                "Multiple sources resolve to the same output path: {}",
                output.display()
            )));
        }
        if sources.contains(output) {
            return Err(Error::new(format!(
                "Output path would overwrite a source file: {}. Choose a separate output folder.",
                output.display()
            )));
        }
        if output.exists() {
            return Err(Error::new(format!(
                "Output already exists: {}. Move it or choose another output folder.",
                output.display()
            )));
        }
    }
    Ok(())
}

fn unsupported(path: &Path, extensions: &[&str]) -> Error {
    Error::new(format!(
        "Unsupported input extension '.{}' for '{}'. Accepted: {}.",
        extension(path),
        path.display(),
        extensions.join(", ")
    ))
}
