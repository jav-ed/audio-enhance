# Audio Enhance browser notices

The Audio Enhance engine and shared Voice DSP use the repository's [Islamic Software License C 1.2](../LICENSE). The following components keep their own licenses.

| Component | Upstream and license |
| --- | --- |
| Ceva DPDFNet-2 and DPDFNet-8, 48 kHz HR | Apache-2.0. [Pinned model card and source](https://huggingface.co/Ceva-IP/DPDFNet/tree/dd6818d00f50c836fed43a6243ebe49116de5964) |
| HushMic v1.0.0, STFT and attenuation limiter | MIT OR Apache-2.0. [Source](https://github.com/Fovty/hushmic/tree/v1.0.0), [MIT](Dsp/src/Hushmic/LICENSE-MIT), [Apache-2.0](Dsp/src/Hushmic/LICENSE-APACHE) |
| Microsoft ONNX Runtime Web 1.31.1 | MIT. [Source](https://github.com/microsoft/onnxruntime/tree/v1.31.1), [MIT](https://github.com/microsoft/onnxruntime/blob/v1.31.1/LICENSE), [third-party notices](https://github.com/microsoft/onnxruntime/blob/v1.31.1/ThirdPartyNotices.txt) |
| Mediabunny 1.66.5 | MPL-2.0. [Unmodified corresponding source](https://registry.npmjs.org/mediabunny/-/mediabunny-1.66.5.tgz), [MPL-2.0](https://www.mozilla.org/MPL/2.0/) |
| @audio/decode-opus 1.3.3 packet core | MIT wrapper, BSD-3-Clause libopus. [Versioned source](https://registry.npmjs.org/@audio/decode-opus/-/decode-opus-1.3.3.tgz) |
| @wasm-audio-decoders/flac 0.2.10 packet driver | MIT wrapper, BSD-3-Clause libFLAC. [Driver source](https://github.com/eshaz/wasm-audio-decoders/tree/6fe55b9a29543d0a5a2d896338c39199a81d9a58/src/flac) · [libFLAC source](https://github.com/xiph/flac/tree/1507800de4b70e21be71f38caa0d9079d0bc6e45) |
| @wasm-audio-decoders/ogg-vorbis 0.1.20 packet driver | MIT wrapper, BSD-3-Clause libvorbis and libogg. [Driver source](https://github.com/eshaz/wasm-audio-decoders/tree/6fe55b9a29543d0a5a2d896338c39199a81d9a58/src/ogg-vorbis) · [libvorbis source](https://github.com/xiph/vorbis/tree/84c023699cdf023a32fa4ded32019f194afcdad0) · [libogg source](https://github.com/xiph/ogg/tree/3069cc2bb44160982cdb21b2b8f0660c76b17572) |
| @wasm-audio-decoders/common 9.0.7, simple-yenc 1.0.4 and puff | MIT for the JavaScript, zlib license for puff. [Common source](https://github.com/eshaz/wasm-audio-decoders/tree/e4f7eef8cda48719a884023582d8efc5b8d76f6c/src/common) · [simple-yenc source](https://registry.npmjs.org/simple-yenc/-/simple-yenc-1.0.4.tgz) · [puff source](https://github.com/madler/zlib/tree/master/contrib/puff) |
| Hound 3.5.1 | Apache-2.0. [Source](https://docs.rs/crate/hound/3.5.1/source/) |
| Rubato 5.1.0 and its streaming adapter crates | MIT OR Apache-2.0. [Source](https://docs.rs/crate/rubato/5.1.0/source/) |
| RustFFT, num-complex and their numeric dependencies | MIT OR Apache-2.0. [RustFFT](https://docs.rs/crate/rustfft/6.4.1/source/), [num-complex](https://docs.rs/crate/num-complex/0.4.6/source/) |
| wasm-bindgen, js-sys and their support crates | MIT OR Apache-2.0. [wasm-bindgen](https://docs.rs/crate/wasm-bindgen/0.2.129/source/), [js-sys](https://docs.rs/crate/js-sys/0.3.106/source/) |
| Rust standard library and compiler builtins for the WASM target | MIT OR Apache-2.0. [Rust sources and license](https://github.com/rust-lang/rust) · [Compiler builtins](https://github.com/rust-lang/compiler-builtins) |

The build gathers the license texts, ONNX Runtime third-party notices, and the exact Rust crate notices in [Third_Party_Licenses.txt](Generated/Public/Third_Party_Licenses.txt). Publish that file with this summary.

Resolved Rust versions are in [Dsp/Cargo.lock](Dsp/Cargo.lock).
