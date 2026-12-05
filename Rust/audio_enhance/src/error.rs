use std::fmt;

use voice_dsp::DspError;

/// Every failure is a hard error whose message says what to change.
#[derive(Debug)]
pub struct Error(pub String);

impl Error {
    pub fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}

impl fmt::Display for Error {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl From<DspError> for Error {
    fn from(error: DspError) -> Self {
        Self(error.0)
    }
}

pub type Result<T> = std::result::Result<T, Error>;
