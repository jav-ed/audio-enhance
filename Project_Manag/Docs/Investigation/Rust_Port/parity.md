# Parity: does the Rust voice chain sound like the approved one?

The Rust port (`Rust/voice_dsp/`) must produce the sound the owner approved. Since 2026-12-05 that is the final chain of the [noise model decision](../../Decisions/noise_Model.md): DPDFNet-8, tone match, pause reducer, then chain E without its mud cut. Its reference is the Python render the owner chose by listening. This page records how the Rust output was checked against it and what differs. Speed is in [Benchmark](benchmark.md).

## Method

- **Input:** the Lvl_0 gain-test take (31.4 s, 48 kHz).
- **Reference:** the Python render of the final chain, written by Scratch scripts (`Scratch/Model_Compare/`) from Python's stages and the `dpdfnet` 0.6.0 package on ONNX Runtime.
- **Check 1, everything after the denoiser:** Rust's tone match, pause reducer and chain, fed the same DPDFNet output as Python (the `restore_parity` example of `voice_dsp`, removed with the Python renders on 2026-12-07 and kept in git history).
- **Check 2, end to end:** the `voice-chain` binary from the raw take, with Rust's own DPDFNet-8.

## Check 1, after the denoiser: identical

| Measure | Value |
|---|---|
| Length | 1,506,083 samples in both |
| Largest sample difference | 1.5e-8 |
| Difference level | 201 dB below the signal |

That is float rounding only. The ports follow SciPy exactly:
- `welch`: periodic Hann window, half overlap, constant detrend.
- `firwin2`: its frequency grid and Hamming window.
- The centred FFT convolution.
- `uniform_filter1d` and `maximum_filter1d`, in their "reflect" mode.

The chain's stages (high-pass, compressor, de-esser, EQ, BS.1770 loudness, true-peak limiter) were already matched to 214 dB before the mud cut came out.

## Check 2, end to end: inaudibly different

| Measure | Single stream | Parallel, 12 segments, 30 s warm-up |
|---|---|---|
| Timing | identical (the model's 50 ms delay is compensated) | identical |
| Difference level from the Python reference | 53 dB below the signal | see below |
| Largest sample difference | 0.011 | |

It is the same model file and the same ONNX Runtime. What differs is the framing around it: the Python package runs its own offline STFT over the whole file, while `hushmic-denoiser` streams 10 ms hops. The model's attenuation limit is applied the same way in both: the noisy spectrum is mixed back in, aligned 4 frames late.

## The parallel path changes the sound slightly

Splitting a take gives each segment a different history, and DPDFNet-8 remembers longer than DeepFilterNet 3 did; it was fine-tuned on 30 to 40 s segments. Measured on the 1-minute file split once at 30 s, against the single stream:

| Warm-up before each segment | Whole file | Worst 10 ms |
|---|---|---|
| 10 s (enough for DeepFilterNet 3) | -34.8 dB | -9.0 dB, an audible risk |
| 20 s | -45.3 dB | -15.5 dB |
| 29 s | -58.5 dB | -31.0 dB |

The warm-up is therefore 30 s (`denoise::WARM_UP_SECONDS`). At that point the whole-file difference sits below the gap between the Rust and Python streams themselves.

## The model file is checked

The denoiser refuses any file whose SHA-256 is not that of the `dpdfnet8_48khz_hr.onnx` used in the listening test (`7b3afbb2…5f631`), so a wrong or damaged model fails instead of changing the sound.

## What this does not cover

- **A listening test of the Rust output.** The numbers say there is nothing to hear; the owner's ears have the final word, as in [Goal](../Voice_Workflow/goal.md).
- **Sample rates other than 48 kHz with denoising.** DPDFNet runs at 48 kHz only, and the Rust denoiser refuses other rates with a clear error. Every recording so far is 48 kHz.

## Earlier: the DeepFilterNet 3 port

Until 2026-12-05 the Rust denoiser was DeepFilterNet 3 through libDF and tract. Without denoising it matched Python to 214 dB, and with it to 59 dB below the signal. It was replaced by the noise model decision; its benchmark stays in [Benchmark](benchmark.md) for comparison.
