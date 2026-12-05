/// One biquad, normalized so a0 = 1: `[b0, b1, b2, a1, a2]`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Section {
    pub b: [f64; 3],
    pub a: [f64; 2],
}

impl Section {
    /// From raw coefficients with any a0, the way the RBJ cookbook writes them.
    pub fn from_raw(b: [f64; 3], a: [f64; 3]) -> Self {
        Self {
            b: [b[0] / a[0], b[1] / a[0], b[2] / a[0]],
            a: [a[1] / a[0], a[2] / a[0]],
        }
    }
}

/// Run the sections in series from a zero state, direct form II transposed: the
/// same arithmetic as SciPy's `sosfilt` and `lfilter`.
pub fn sos_filter(sections: &[Section], samples: &[f64]) -> Vec<f64> {
    let mut output = samples.to_vec();
    for section in sections {
        let [b0, b1, b2] = section.b;
        let [a1, a2] = section.a;
        let (mut z1, mut z2) = (0.0, 0.0);
        for value in output.iter_mut() {
            let x = *value;
            let y = b0 * x + z1;
            z1 = b1 * x - a1 * y + z2;
            z2 = b2 * x - a2 * y;
            *value = y;
        }
    }
    output
}
