//! Linear filters: second-order sections, their filtering, and the designs the
//! chain needs (Butterworth high-pass and band-pass, RBJ peaking and high shelf).

pub mod butterworth;
pub mod eq;
pub mod moving;
pub mod sos;

pub use sos::{sos_filter, Section};
