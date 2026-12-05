//! Gain that follows the signal: the compressor and the de-esser built on it.

pub mod compressor;
pub mod de_esser;

pub use compressor::{compress, Compressor};
pub use de_esser::de_ess;
