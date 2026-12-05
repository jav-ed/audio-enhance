# Benchmark: the voice chain in Python and Rust

How long the voice chain takes and how much memory it needs. Since 2026-12-05 the chain runs DPDFNet-8 ([noise model decision](../../Decisions/noise_Model.md)), so the current numbers are in the first section. The DeepFilterNet 3 numbers below it are the earlier port, kept for comparison. Sound parity is in [Parity](parity.md).

## Current chain: DPDFNet-8 in Rust

- **Machine:** the owner's laptop, Intel Core i5-1235U (2 performance and 8 efficiency cores, 12 threads, 15 W), 31 GB RAM.
- **Input:** the Lvl_0 take repeated to 1 and 10 minutes.
- **Measured:** each step's time as reported by `voice-chain`.
- **Busy machine:** one series was skewed by another program using about 9.5 cores (load average 28). Only runs on a quiet machine (load average under 7) are shown.

| Run | Noise removal | Everything else | Peak memory |
|---|---|---|---|
| Lvl_0, 31 s, single stream | 13.1 s | 0.4 s | 0.2 GB |
| 1 min, single stream | 23.5 s | 0.8 s | 0.2 GB |
| 1 min, 12 segments, 30 s warm-up | 68.1 s | 0.7 s | 0.6 GB |
| 10 min, 2 segments | 185.2 s | | |
| 10 min, 4 segments | 203.3 s | | |
| 10 min, 6 segments | 197.8 s | | |
| 10 min, 12 segments | 188.8 s | 7.4 s | 1.8 GB |

On one fast core, Rust and the Python `dpdfnet` package take the same time (29.1 s and 31.1 s on the 31 s take; 44.3 s and 44.2 s on a slow core): both run the same model on ONNX Runtime with one thread. Tone match and the pause reducer add about 0.2 s per 30 s.

What the numbers say:

- **DPDFNet-8 is the cost.** It runs at about 0.4 times real time on one fast core, about 12 times DeepFilterNet 3's arithmetic. 10 minutes of audio take about 3 minutes.
- **More segments do not help on this laptop.** 2 to 12 segments all land between 185 and 203 s. Each worker reads the 15 MB model from memory for every 10 ms hop, so the workers share one memory bus and the 15 W power budget. The 30 s warm-up each segment needs ([Parity](parity.md)) adds work on top. `denoise::segments_for` therefore uses one stream below 2 minutes and 2 segments above.
- **Short takes run as one stream.** With 12 segments, 1 minute took 68 s against 23.5 s, because every segment repeated up to 30 s of warm-up.

## The fast option: DPDFNet-2 (`--fast`)

Measured 2026-12-05 with the installed `audio-enhance` CLI on the same files, whole run (read to write), quiet machine (load average under 3). DPDFNet-8 on 1 minute ran again in the same session, because the two runs differ by which core the scheduler picks (23.5 s above, 30.1 s here).

| Run | DPDFNet-8 (default) | DPDFNet-2 (`--fast`) | Faster by |
|---|---|---|---|
| Lvl_0, 31 s, one stream | 12.9 s | 5.0 s | 2.6 times |
| 1 min, one stream | 30.1 s | 9.5 s | 3.2 times |
| 10 min, 2 segments | 185 to 203 s (table above) | 89.7 s | about 2.1 times |

Peak memory is the same for both models: 0.25 GB on 1 minute, 1.85 GB on 10 minutes. On 10 minutes the gain is smaller, because the two parallel workers share the memory bus and the 15 W power budget with either model. How the two sound differs is in the [Noise model decision](../../Decisions/noise_Model.md); by ear the owner heard no big difference on Lvl_0.

## The GPU does not help

The laptop's NVIDIA GeForce MX550 (2 GB) was tried on 2026-12-05 through ONNX Runtime 1.32's CUDA provider, with CUDA and cuDNN from NVIDIA's pip packages (`Scratch/Model_Compare/gpu_Test.py`).

- **Far slower than the CPU.** The CPU runs 1 minute of hops in about 25 s; the GPU had not finished the same minute after 16 minutes, and 2 seconds of audio did not finish within 2 minutes.
- **Why:** DPDFNet must run one 10 ms hop at a time, because each hop needs the model's memory from the one before. Every hop is a small piece of work, and on the GPU each of the model's many small steps carries a fixed start-up cost, so the GPU sat 62 % idle, waiting. A model that cannot work on many hops at once does not suit a GPU, and least of all an entry-level one.
- **Not the cause:** memory (the test used 142 MB of the 2 GB) or another program (Rayshot held 196 MB but used no GPU time).

The remaining speed lever is HushMic's native engine (Ceva's C runtime, 8-bit weights, about half the CPU of ONNX Runtime). Its output differs from ONNX's by 35 to 39 dB, so it would need a listening check first ([Runtimes](runtimes.md)).

## Earlier: DeepFilterNet 3 in Python and Rust

### Method

- **Machine:** the owner's laptop, Intel Core i5-1235U (2 performance and 8 efficiency cores, 12 threads), 31 GB RAM, on mains power, with desktop apps open.
- **Input:** the Lvl_0 take (31.4 s, 48 kHz) repeated end to end to 1, 10 and 30 minutes.
- **Python:** each step timed separately by `Scratch/Benchmark/bench_Python.py`. Decoding and writing are not included.
- **Rust:** the `voice-chain` binary, which reports its own step times, run by `bench_Rust.py`. Peak memory is the process's maximum resident size.
- **Noise:** the same run can vary a lot on this laptop (power states, other apps). Where a number moved, both runs are shown.

### Results

Seconds, except memory.

| | 1 min | 10 min | 30 min |
|---|---|---|---|
| **Python** DSP chain (all stages after denoising) | 4.2 | 36.9 | 99.5 |
| **Rust** DSP chain | 0.9 | 9.3 | 34.6 |
| **Python** DeepFilterNet (PyTorch, whole file) | 14.2 / 37.7 | 18.9 / 76.4 | 50.2 / 86.3 |
| **Rust** DeepFilterNet, parallel (12 segments) | 5.9 | 31.7 | 101.7 |
| **Rust** DeepFilterNet, single stream | 10.4 | 129.4 (busy machine) | 245.4 |
| **Python** total | 18.7 / 42.1 | 56.8 / 114.1 | 193.1 / 188.1 |
| **Rust** total, parallel | 7.4 | 42.6 | 140.9 |
| **Python** peak memory | | | 16.4 GB |
| **Rust** peak memory | 0.4 GB | 1.4 GB | 4.5 GB |

Noise removal only, on 10 minutes, alternating the engines twice:

| Engine | Run 1 | Run 2 |
|---|---|---|
| PyTorch | 12.0 s | 60.2 s |
| Rust parallel | 25.9 s | 28.0 s |
| Rust single stream | 79.1 s | 41.6 s |

### What the numbers say

- **The DSP chain is 3 to 4.5 times faster in Rust.** Python's time goes into the compressor and the de-esser, which both run a per-sample Python loop, and into the true-peak limiter.
- **Noise removal: PyTorch is the fastest at its best, Rust parallel is the steadiest.** PyTorch on the whole file swung between 1.2 and 6 s per minute of audio. Rust in parallel held about 2.7 to 3.4 s per minute. libDF's single stream is the slowest on a desktop, because it runs one 10 ms frame at a time on one core. That mode is what a phone app would use, live.
- **Memory: Rust needs about a quarter.** Python peaked at 16.4 GB on 30 minutes; Rust at 4.5 GB. Rust can go much lower, since nothing in the chain needs the whole file at once except the two loudness measurements.
- **Install size:** the Python environment is 962 MB, 670 MB of it PyTorch. The Rust binary is 28 MB with the model inside.

### The parallel path changed the sound slightly

Splitting a take into segments gives each one a different history. The model keeps state (running averages and recurrent layers), so the output moves a little:

| Setting | Difference from the single stream |
|---|---|
| 2 s warm-up, segments end on zeros | 33 dB below the signal; -7.7 dB at one join |
| plus 0.5 s of real audio after each segment | 34 dB below; worst join -10.9 dB |
| 10 s warm-up (used then) | 49 dB below the signal; worst moment 0.021 at 24.18 s, a few ms long |

With one segment, the parallel path is identical to the stream, sample for sample. The single stream matches Python at 59 dB below the signal. With 10 s of warm-up the difference is too small to hear in the numbers' terms, but it is not zero. A listening check of one long file would settle it. Until then the stream path stays available.

### Not covered

- An idle machine with a fixed CPU frequency. These numbers are a laptop under normal use.
- ONNX Runtime instead of tract (see [Runtimes](runtimes.md)). It is the next speed lever for noise removal, and on Android.
- Decoding and encoding video: FFmpeg's work, the same for both languages.
