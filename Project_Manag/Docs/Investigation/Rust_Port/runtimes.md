# Runtimes and libraries for the Rust voice chain

What the voice chain is built from, which library runs the noise model and why, and what an Android app would use. Checked 2026-12-05. The measured outcome is in [Benchmark](benchmark.md) and [Parity](parity.md).

## What the chain is made of

| Piece | Rust crate `voice_dsp` | Notes |
|---|---|---|
| Compressor, de-esser, EQ curves, limiter logic, chain order | Our own code | Ports of the Python stages |
| Filter design and filtering, 4x oversampling, moving windows | Our own code | Written to give SciPy's exact numbers |
| BS.1770 loudness | Our own code | `ebur128` is the proven alternative if pyloudnorm parity stops mattering |
| Tone match: Welch spectrum, `firwin2` FIR, FFT convolution | Our own code on `rustfft` | `restore/` and `spectral/` |
| Pause reducer | Our own code | `restore/pause_reducer.rs` |
| Noise removal (DPDFNet-8) | `hushmic-denoiser` on ONNX Runtime | See below |
| WAV input and output | `hound` | |

## Which library runs DPDFNet

The model file is `dpdfnet8_48khz_hr.onnx` (Ceva, Apache-2.0). It is the file the owner's listening test used, pinned by its SHA-256 in `denoise.rs`. Three ways to run it from Rust were weighed:

| | `hushmic-denoiser` (chosen) | sherpa-onnx | Our own `ort` wrapper |
|---|---|---|---|
| Runs `dpdfnet8_48khz_hr` | Yes, the file as published | No: its model release has `dpdfnet2_48khz_hr` but not the 8-block 48 kHz model; we would need our own export with sherpa's metadata | Yes |
| Attenuation limit | Yes, the same blend as the Python package (noisy spectrum mixed back in, 4 frames late) | Yes | We would write it |
| Rust | Plain Rust library, `Send` types | Official Rust crate (`sherpa-onnx` 2.0.3) over a C++ core | |
| Android | Possible, not its focus | Official Kotlin library with DPDFNet, offline and streaming | |
| Maturity | One maintainer, MIT or Apache-2.0, release v1.0.0, not on crates.io (git tag) | Large project (k2-fsa), on crates.io | About 300 lines of STFT and state handling to own |

**Decision:** `hushmic-denoiser` for the desktop chain, because it runs the exact model we approved, and its output matches the Python package to 53 dB below the signal. It sits behind our own `denoise.rs`, so a swap touches one file. For the Quran app on Android, sherpa-onnx with `dpdfnet2_48khz_hr` (the phone-sized model) is the candidate.

## ONNX Runtime in the binary

`hushmic-denoiser` uses `ort` 2.0.0-rc.12. By default it loads a system `libonnxruntime.so` at runtime, and this machine has none. The crate therefore turns that off and enables `ort`'s `download-binaries`: at build time, `ort` fetches a checksummed, statically linked ONNX Runtime. The `voice-chain` binary needs nothing installed besides the model file.

## Speed levers

- **More CPU cores:** little gain on the 15 W laptop. 2 to 12 segments all take about 3 minutes for 10 minutes of audio ([Benchmark](benchmark.md)).
- **GPU (MX550 through CUDA):** far slower. DPDFNet runs one 10 ms hop at a time, and on the GPU each hop's many small steps carry a fixed start-up cost ([Benchmark](benchmark.md)).
- **HushMic's native engine (not used):** Ceva's own C runtime (`native` feature, x86-64 with AVX2), with 8-bit weights. It needs about half the CPU of ONNX Runtime, but its output differs from ONNX's by 35 to 39 dB. It would need a listening check before it could replace the approved sound.

## DeepFilterNet's state (the earlier model)

- **Releases:** the latest is still **0.5.6** (2023-08-31). Since then there have been only small fixes (the last code change 2024-09-25) and no newer model.
- **The earlier Rust port** ran DeepFilterNet 3 through its own Rust library, libDF, with tract (a pure-Rust ONNX runtime). It needed a git dependency and a tract pin to 0.21.4, because later tract versions moved to ndarray 0.16. Both went away with the switch to DPDFNet.

## Sources

- [DPDFNet repository](https://github.com/ceva-ip/DPDFNet) and [paper](https://arxiv.org/abs/2512.16420)
- [HushMic](https://github.com/Fovty/hushmic) (`crates/hushmic-denoiser`, `docs/comparison.md`)
- [sherpa-onnx](https://github.com/k2-fsa/sherpa-onnx) (`speech-enhancement-models` release, DPDFNet examples)
- [DeepFilterNet repository](https://github.com/Rikorose/DeepFilterNet)
