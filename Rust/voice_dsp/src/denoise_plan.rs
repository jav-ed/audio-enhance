//! Sample bounds of the offline 48 kHz DPDFNet segments.

pub const SAMPLE_RATE: u32 = 48_000;
// In the Dec 5 comparison, 29 s of warm-up held the whole-take difference
// from a single uninterrupted DPDFNet-8 stream to -58.5 dB.
pub const WARM_UP_SECONDS: f64 = 30.0;
// Real audio preserves the model's lookahead around the last retained frames.
const LEAD_OUT_SECONDS: f64 = 0.5;

pub fn segments_for(samples: usize) -> usize {
    let seconds = samples as f64 / SAMPLE_RATE as f64;
    if seconds < 4.0 * WARM_UP_SECONDS {
        1
    } else {
        2
    }
}

pub struct Segment {
    pub input_start: usize,
    pub core_start: usize,
    pub core_end: usize,
    pub input_end: usize,
}

pub fn bounds(
    samples: usize,
    segments: usize,
    warm_up_seconds: f64,
) -> impl Iterator<Item = Segment> {
    let warm_up = (warm_up_seconds * SAMPLE_RATE as f64) as usize;
    let lead_out = (LEAD_OUT_SECONDS * SAMPLE_RATE as f64) as usize;
    let segment_length = samples.div_ceil(segments).max(1);
    (0..samples).step_by(segment_length).map(move |start| {
        let end = (start + segment_length).min(samples);
        Segment {
            input_start: start.saturating_sub(warm_up),
            core_start: start,
            core_end: end,
            input_end: (end + lead_out).min(samples),
        }
    })
}
