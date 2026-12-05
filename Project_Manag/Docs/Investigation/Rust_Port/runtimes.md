# Runtimes and libraries for a Rust (or Android) voice chain

What the voice chain depends on, what exists for each piece in Rust and on Android, and the state of DeepFilterNet itself. Checked 2026-12-05. It answers "how hard is a port" and "what would the Quran app need"; the measured outcome is in [Benchmark](benchmark.md) and [Parity](parity.md).

## What the chain is made of

| Piece | Python today | Rust port | Notes |
|---|---|---|---|
| Compressor, de-esser, EQ curves, limiter logic, chain order | Our own code | Straight port, no library | About 600 lines in `Rust/voice_dsp/` |
| Filter design and filtering, 4x oversampling, moving max and mean | SciPy | Our own code (about 150 lines) | Written to give SciPy's exact numbers |
| BS.1770 loudness | pyloudnorm | Our own code (about 90 lines) | `ebur128` (a port of libebur128) is the proven alternative if exact pyloudnorm parity stops mattering |
| Noise removal | DeepFilterNet through PyTorch | DeepFilterNet's own Rust library, libDF, with tract | See below |
| WAV input and output | SciPy | `hound` | |

Apart from noise removal, the only libraries are `num-complex` (for filter design) and `hound`.

## DeepFilterNet's state

- The latest release is still **0.5.6** (2023-08-31), the version the Python path locks. Since then there have been only small fixes, the last code change on 2024-09-25, plus a license note on 2026-11-06. There is no newer model.
- DeepFilterNet is written in Rust at its core: `libDF` (crate `deep_filter`, library `df`) runs the official ONNX export through **tract**, a pure-Rust ONNX runtime. The DeepFilterNet 3 model is embedded in the binary.
- crates.io only has an old `deep_filter` 0.2.5, so the port uses a git dependency pinned to a commit. libDF asks for tract `^0.21` but uses ndarray 0.15. tract 0.21.7 and later moved to ndarray 0.16 and break its build, so tract is pinned to 0.21.4, the version in libDF's own lockfile.
- A successor exists: **DPDFNet** by Ceva ([repository](https://github.com/ceva-ip/DPDFNet), Apache-2.0 including the weights, v0.6.0 of 2026-07-05). It extends DeepFilterNet2 with dual-path recurrent blocks and reports better scores. A first web search missed its packaging, but it is ready to use:
  - 48 kHz models `dpdfnet2_48khz_hr` and `dpdfnet8_48khz_hr` (2.4 and 7.2 GMACs), plus 8 and 16 kHz ones;
  - ONNX and TFLite exports, a PyPI package (`dpdfnet`, ONNX Runtime, with `--attn-limit-db`), and a streaming API;
  - about 60 community integrations (the repository's `COMMUNITY.md`), among them Rust with ONNX Runtime (HushMic) and Android apps through sherpa-onnx.

  It is a real candidate to replace DeepFilterNet 3, on the desktop and in an Android app. The paper's claims are summarized in [DPDFNet paper](../../Research/dpdfnet_Paper.md); our own test is [Model comparison](../Noise_Model/model_Comparison.md).

## ONNX runtimes: tract or ONNX Runtime

| | tract (in use) | ONNX Runtime (`ort` crate, Android AAR) |
|---|---|---|
| Language | Pure Rust | C++ library with Rust and Kotlin bindings |
| Speed | One 10 ms frame at a time on one core | Usually several times faster per frame (SIMD kernels, thread pools); not measured here |
| Android | Cross-compiles like any Rust crate | Official, widely used Android package, callable from Kotlin directly |
| Size | Small | Adds about 10 to 20 MB of native libraries |

For a phone app, ONNX Runtime is the better-trodden road. For our desktop CLI, the parallel tract path is measured in [Benchmark](benchmark.md).

## Sources

- [DeepFilterNet repository](https://github.com/Rikorose/DeepFilterNet) (releases, libDF, models)
- [DPDFNet: Boosting DeepFilterNet2 via Dual-Path RNN](https://arxiv.org/abs/2512.16420v2) and its [repository](https://github.com/ceva-ip/DPDFNet)
