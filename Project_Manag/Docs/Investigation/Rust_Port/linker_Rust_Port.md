# linker_Rust_Port

Moving the voice chain from Python to Rust, for speed and for reuse in other projects (an Android app reaches Rust much more easily than Python). Started 2026-12-05. The port lives in `Rust/voice_dsp/`: a library with the final chain of the [noise model decision](../../Decisions/noise_Model.md) (DPDFNet-8, tone match, pause reducer, chain E without its mud cut), and a small `voice-chain` binary that runs it on one WAV and reports each step's time. Since the same day it also holds the `audio-enhance` CLI (`Rust/audio_enhance/`), which replaced the Python CLI; see [Architecture](../../Architecture/audio_Pipeline.md).

Findings:
- After the denoiser, the Rust chain gives Python's output to float rounding (201 dB below the signal); end to end it differs 53 dB below the signal.
- DPDFNet-8 runs at about 0.4 times real time on one fast core: 10 minutes take about 3 minutes. More cores barely help on the 15 W laptop, and the MX550 GPU is far slower.
- Parallel segments need 30 s of warm-up, because DPDFNet-8 remembers long.
- The DSP chain is 3 to 4.5 times faster than Python's and needs about a quarter of the memory.

## Docs

- [Parity](parity.md): how the Rust output was checked against the approved Python render: after the denoiser (identical to float rounding), end to end (53 dB below the signal), why the engines differ, how much warm-up the parallel segments need, the model checksum, and what was not checked (a listening test, sample rates other than 48 kHz). Also the earlier DeepFilterNet 3 port's parity.
- [Benchmark](benchmark.md): the DPDFNet-8 chain's time and memory on 1 and 10 minutes, the `--fast` DPDFNet-2 option against it (2 to 3 times faster), why 2 to 12 segments all take about 3 minutes, why the MX550 GPU is far slower, and the earlier DeepFilterNet 3 numbers in Python and Rust for 1 to 30 minutes.
- [Runtimes and libraries](runtimes.md): what the chain is built from per piece, why `hushmic-denoiser` runs DPDFNet-8 and not sherpa-onnx or our own wrapper (sherpa-onnx stays the Android candidate), how ONNX Runtime is linked into the binary, the speed levers tried (cores, GPU, HushMic's native engine), and DeepFilterNet's release state.
