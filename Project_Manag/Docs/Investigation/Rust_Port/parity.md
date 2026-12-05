# Parity: does the Rust voice chain sound like the Python one?

The Rust port (`Rust/voice_dsp/`) must produce the sound the owner approved as chain E. This page records how that was checked on 2026-12-05 and what differs. Speed is in [Benchmark](benchmark.md).

## Method

The input was the Lvl_0 gain-test take (31.4 s, the two camera channels averaged, saved as a float WAV). It went through both chains: `build_pipeline(ProcessingConfig(...)).process(...)` in Python, and the `voice-chain` binary in Rust. Then the two outputs were compared sample by sample.

## Without denoising: identical

| Measure | Value |
|---|---|
| Length | 1,506,083 samples in both |
| Largest sample difference | 3.7e-9 |
| Difference level | 214 dB below the signal |

That is float rounding only: every DSP stage (high-pass, EQ, compressor, de-esser, BS.1770 loudness, true-peak limiter) computes the same numbers as Python. The ports follow SciPy and pyloudnorm exactly: the same filter designs, `sosfilt`'s arithmetic, pyloudnorm's K-weighting coefficients and block rounding, and `resample_poly`'s 81-tap Kaiser filter for the 4x oversampling.

## With DeepFilterNet: inaudibly different

| Measure | Value |
|---|---|
| Length and timing | identical (the stream delay is compensated) |
| Largest sample difference | 8.2e-3 |
| Difference level | 59 dB below the signal |

It is the same model (DeepFilterNet 3), but it runs on a different engine. Python runs the PyTorch checkpoint over the whole file at once. Rust runs the official ONNX export through tract, one 10 ms frame at a time. Neural-network results always move slightly between engines.

libDF also skips its stages on frames it rates as pure noise or already clean. Python's `enhance()` never does that, so the Rust denoiser sets those thresholds out of reach to match the approved sound (`Rust/voice_dsp/src/denoise.rs`).

The parallel path splits a take into one segment per core. Each segment starts 2 s early so the model's memory settles; that lead-in output is dropped. Its difference from the single stream is in [Benchmark](benchmark.md).

## What this does not cover

- A listening test of the Rust output. The numbers say there is nothing to hear; the owner's ears have the final word, as in [Goal](../Voice_Workflow/goal.md).
- Sample rates other than 48 kHz with denoising. The Rust denoiser refuses them with a clear error; Python resamples. Every recording so far is 48 kHz.
