//! Moving mean and maximum as SciPy's `uniform_filter1d` and `maximum_filter1d` with
//! their defaults: mode "reflect" (the edge sample repeats, `d c b a | a b c d`) and
//! origin 0, so a window of `size` covers `[i - size / 2, i - size / 2 + size)`.

use std::collections::VecDeque;

use crate::error::{DspError, Result};

pub fn moving_mean(values: &[f64], size: usize) -> Result<Vec<f64>> {
    let extended = reflect_extend(values, size)?;
    let mut sum: f64 = extended[..size].iter().sum();
    let mut output = Vec::with_capacity(values.len());
    for index in 0..values.len() {
        output.push(sum / size as f64);
        if index + 1 < values.len() {
            sum += extended[index + size] - extended[index];
        }
    }
    Ok(output)
}

pub fn moving_maximum(values: &[f64], size: usize) -> Result<Vec<f64>> {
    let extended = reflect_extend(values, size)?;
    let mut candidates: VecDeque<usize> = VecDeque::new();
    let mut output = Vec::with_capacity(values.len());
    for (index, &value) in extended.iter().enumerate() {
        while candidates
            .back()
            .is_some_and(|&back| extended[back] <= value)
        {
            candidates.pop_back();
        }
        candidates.push_back(index);
        if candidates[0] + size <= index {
            candidates.pop_front();
        }
        if index + 1 >= size {
            output.push(extended[candidates[0]]);
        }
    }
    Ok(output)
}

// The signal with size / 2 reflected samples before it and the rest after it.
fn reflect_extend(values: &[f64], size: usize) -> Result<Vec<f64>> {
    if size == 0 || size > values.len() {
        return Err(DspError::new(format!(
            "A moving window of {size} samples needs at least that many samples, got {}.",
            values.len()
        )));
    }
    let before = size / 2;
    let after = size - before - 1;
    let mut extended = Vec::with_capacity(values.len() + size - 1);
    extended.extend(values[..before].iter().rev());
    extended.extend_from_slice(values);
    extended.extend(values[values.len() - after..].iter().rev());
    Ok(extended)
}
