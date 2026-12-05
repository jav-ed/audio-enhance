//! Running FFmpeg, FFprobe and MediaInfo, and writing outputs atomically.

use std::io::Write;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use serde_json::Value;

use crate::error::{Error, Result};

pub fn require_command(name: &str) -> Result<()> {
    let found = std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join(name).is_file()))
        .unwrap_or(false);
    if !found {
        return Err(Error::new(format!(
            "Required system command '{name}' was not found on PATH. Install FFmpeg and \
             MediaInfo before processing videos."
        )));
    }
    Ok(())
}

/// Run a command, feed it `input` on stdin, return its stdout; non-zero exit fails.
pub fn run(arguments: &[String], input: Option<&[u8]>, purpose: &str) -> Result<Vec<u8>> {
    let (program, rest) = arguments
        .split_first()
        .ok_or_else(|| Error::new("Internal error: empty command."))?;
    let mut child = Command::new(program)
        .args(rest)
        .stdin(if input.is_some() {
            Stdio::piped()
        } else {
            Stdio::null()
        })
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .spawn()
        .map_err(|error| {
            Error::new(format!(
                "Could not start {program} while {purpose}: {error}"
            ))
        })?;
    // Feed stdin from a thread: FFmpeg writes while it reads, and a full stdout pipe
    // would otherwise block both processes.
    let writer = match (input, child.stdin.take()) {
        (Some(bytes), Some(mut stdin)) => {
            let bytes = bytes.to_vec();
            Some(std::thread::spawn(move || stdin.write_all(&bytes)))
        }
        _ => None,
    };
    let output = child
        .wait_with_output()
        .map_err(|error| Error::new(format!("{program} failed while {purpose}: {error}")))?;
    if let Some(writer) = writer {
        let written = writer
            .join()
            .map_err(|_| Error::new(format!("The stdin writer for {program} panicked.")))?;
        if let (Err(error), true) = (written, output.status.success()) {
            return Err(Error::new(format!(
                "Could not send audio to {program} while {purpose}: {error}"
            )));
        }
    }
    if !output.status.success() {
        return Err(Error::new(format!(
            "{program} failed while {purpose}: {}",
            String::from_utf8_lossy(&output.stderr).trim()
        )));
    }
    Ok(output.stdout)
}

pub fn run_json(arguments: &[String], purpose: &str) -> Result<Value> {
    let stdout = run(arguments, None, purpose)?;
    let value: Value = serde_json::from_slice(&stdout)
        .map_err(|error| Error::new(format!("Malformed JSON while {purpose}: {error}")))?;
    if !value.is_object() {
        return Err(Error::new(format!(
            "Expected a JSON object while {purpose}."
        )));
    }
    Ok(value)
}

/// A hidden temporary path beside `path`; `finalize` renames it into place.
pub fn temporary_beside(path: &Path) -> Result<PathBuf> {
    let parent = path
        .parent()
        .ok_or_else(|| Error::new(format!("Output '{}' has no folder.", path.display())))?;
    std::fs::create_dir_all(parent)
        .map_err(|error| Error::new(format!("Cannot create '{}': {error}", parent.display())))?;
    let name = path
        .file_name()
        .ok_or_else(|| Error::new(format!("Output '{}' has no file name.", path.display())))?
        .to_string_lossy();
    Ok(parent.join(format!(".{}.{name}", std::process::id())))
}

/// Move a finished temporary file into place. Only after this may a source be deleted.
pub fn finalize(temporary: &Path, path: &Path) -> Result<()> {
    if path.exists() {
        let _ = std::fs::remove_file(temporary);
        return Err(Error::new(format!(
            "Refusing to overwrite existing output '{}'. Choose another output folder.",
            path.display()
        )));
    }
    std::fs::rename(temporary, path).map_err(|error| {
        let _ = std::fs::remove_file(temporary);
        Error::new(format!("Could not finalize '{}': {error}", path.display()))
    })
}
