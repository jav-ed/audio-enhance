use std::fmt;

/// Every failure is a hard error with a message that says what to change.
#[derive(Debug, Clone, PartialEq)]
pub struct DspError(pub String);

impl DspError {
    pub fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}

impl fmt::Display for DspError {
    fn fmt(&self, formatter: &mut fmt::Formatter<'_>) -> fmt::Result {
        formatter.write_str(&self.0)
    }
}

impl std::error::Error for DspError {}

pub type Result<T> = std::result::Result<T, DspError>;
