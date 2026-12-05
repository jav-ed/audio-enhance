# linker_Rust_Port

Whether the voice chain should move from Python to Rust, and what that takes. Started 2026-12-05. Two reasons drove it: speed, and reuse in other projects (an Android app reaches Rust through JNI much more easily than Python). The port lives in `Rust/voice_dsp/`: a library with the full voice chain, including DeepFilterNet through its own Rust library, and a small `voice-chain` binary that runs it on one WAV and reports each step's time.

Findings so far:
- Without noise removal, the Rust chain gives Python's output to float rounding.
- With noise removal, the difference sits 59 dB below the voice.
- The DSP chain is 3 to 4.5 times faster in Rust and needs about a quarter of the memory.
- Noise removal is the open question. PyTorch is fastest at its best but swings by up to 5 times between runs. libDF's single stream is slow on a desktop, and the parallel path is steady but not sample-identical.

## Docs

- [Parity](parity.md): how the Rust output was checked against the approved Python chain E: sample by sample without denoising (identical), with denoising (59 dB below the voice), why the engines differ, and what was not checked (a listening test, sample rates other than 48 kHz).
- [Benchmark](benchmark.md): seconds and peak memory per step for 1, 10 and 30 minutes in both languages, a noise-removal head-to-head, what the numbers mean, and how much the parallel noise removal changes the sound at each warm-up setting.
- [Runtimes and libraries](runtimes.md): what the chain is built from and its Rust equivalent per piece, DeepFilterNet's release state (0.5.6 is still the latest) and its Rust library with the tract pin, DPDFNet (a packaged successor with ONNX, TFLite and Android use; tested on our takes in [Model comparison](../Noise_Model/model_Comparison.md)), and tract against ONNX Runtime for a desktop CLI or an Android app.
