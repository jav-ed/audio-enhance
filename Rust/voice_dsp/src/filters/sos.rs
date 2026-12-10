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
    let mut cascade = Cascade::new(sections);
    samples.iter().map(|&x| cascade.push(x)).collect()
}

/// A cascade retains the two delay values of every section between blocks.
pub struct Cascade(Vec<(Section, [f64; 2])>);

impl Cascade {
    pub fn new(sections: &[Section]) -> Self {
        Self(sections.iter().map(|&s| (s, [0.0; 2])).collect())
    }

    pub fn push(&mut self, mut value: f64) -> f64 {
        for (section, [z1, z2]) in &mut self.0 {
            let [b0, b1, b2] = section.b;
            let [a1, a2] = section.a;
            let next = b0 * value + *z1;
            *z1 = b1 * value - a1 * next + *z2;
            *z2 = b2 * value - a2 * next;
            value = next;
        }
        value
    }
}
