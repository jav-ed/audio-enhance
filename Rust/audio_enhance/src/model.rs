//! Where the DPDFNet model files live: install.sh puts them into
//! `$XDG_DATA_HOME/audio-enhance/models/` (`~/.local/share/...` when unset), and the
//! denoiser checks each file's SHA-256 before use.

use std::path::{Path, PathBuf};

use voice_dsp::denoise::Model;

use crate::error::{Error, Result};

pub fn path_for(model: Model, configured: Option<&Path>) -> Result<PathBuf> {
    if let Some(path) = configured {
        return Ok(path.to_path_buf());
    }
    let path = models_dir()?.join(model.file_name());
    if !path.is_file() {
        return Err(Error::new(format!(
            "The {} model is not installed at '{}'. Run Rust/audio_enhance/install.sh, \
             or pass --model FILE.",
            model.file_name(),
            path.display()
        )));
    }
    Ok(path)
}

fn models_dir() -> Result<PathBuf> {
    let data_home = match std::env::var_os("XDG_DATA_HOME").filter(|value| !value.is_empty()) {
        Some(value) => PathBuf::from(value),
        None => {
            let home = std::env::var_os("HOME").ok_or_else(|| {
                Error::new("Neither XDG_DATA_HOME nor HOME is set; cannot find the model folder. Pass --model FILE.")
            })?;
            PathBuf::from(home).join(".local/share")
        }
    };
    Ok(data_home.join("audio-enhance/models"))
}
