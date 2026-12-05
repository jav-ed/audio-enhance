# Benchmark: Python and Rust voice chain, 1 to 30 minutes

How long the voice chain takes and how much memory it needs, in Python and in Rust, on 1, 10 and 30 minutes of a real take. Measured 2026-12-05. Sound parity is in [Parity](parity.md).

## Method

- **Machine:** the owner's laptop, Intel Core i5-1235U (2 performance and 8 efficiency cores, 12 threads), 31 GB RAM, on mains power, with desktop apps open.
- **Input:** the Lvl_0 take (31.4 s, 48 kHz) repeated end to end to 1, 10 and 30 minutes.
- **Python:** each step timed separately by `Scratch/Benchmark/bench_Python.py`. Decoding and writing are not included.
- **Rust:** the `voice-chain` binary, which reports its own step times, run by `bench_Rust.py`. Peak memory is the process's maximum resident size.
- **Noise:** the same run can vary a lot on this laptop (power states, other apps). Where a number moved, both runs are shown.

## Results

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

## What the numbers say

- **The DSP chain is 3 to 4.5 times faster in Rust.** Python's time goes into the compressor and the de-esser, which both run a per-sample Python loop, and into the true-peak limiter.
- **Noise removal: PyTorch is the fastest at its best, Rust parallel is the steadiest.** PyTorch on the whole file swung between 1.2 and 6 s per minute of audio. Rust in parallel held about 2.7 to 3.4 s per minute. libDF's single stream is the slowest on a desktop, because it runs one 10 ms frame at a time on one core. That mode is what a phone app would use, live.
- **Memory: Rust needs about a quarter.** Python peaked at 16.4 GB on 30 minutes; Rust at 4.5 GB. Rust can go much lower, since nothing in the chain needs the whole file at once except the two loudness measurements.
- **Install size:** the Python environment is 962 MB, 670 MB of it PyTorch. The Rust binary is 28 MB with the model inside.

## The parallel path changes the sound slightly

Splitting a take into segments gives each one a different history. The model keeps state (running averages and recurrent layers), so the output moves a little:

| Setting | Difference from the single stream |
|---|---|
| 2 s warm-up, segments end on zeros | 33 dB below the signal; -7.7 dB at one join |
| plus 0.5 s of real audio after each segment | 34 dB below; worst join -10.9 dB |
| 10 s warm-up (current) | 49 dB below the signal; worst moment 0.021 at 24.18 s, a few ms long |

With one segment, the parallel path is identical to the stream, sample for sample. The single stream matches Python at 59 dB below the signal. With 10 s of warm-up the difference is too small to hear in the numbers' terms, but it is not zero. A listening check of one long file would settle it. Until then the stream path stays available.

## Not covered

- An idle machine with a fixed CPU frequency. These numbers are a laptop under normal use.
- ONNX Runtime instead of tract (see [Runtimes](runtimes.md)). It is the next speed lever for noise removal, and on Android.
- Decoding and encoding video: FFmpeg's work, the same for both languages.
