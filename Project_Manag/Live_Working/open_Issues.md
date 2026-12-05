# Open Issues

This file tracks verified work that remains after the audio and video CLI migration. Completed items belong in the owning architecture or decision document rather than this active list.

## Verification

- Add a small disposable real-video fixture and exercise CFR and VFR output end to end. Unit tests cover strict metadata decisions, but the rebuilt FFmpeg remux path has not yet processed a checked-in representative video.
- Benchmark the compressor and limiter on long recordings. They preserve the established behavior, but real throughput and peak memory have not yet been measured.
- Add an audio-quality comparison procedure for representative speech before changing any DSP parameters.

## DSP quality investigation (in progress, 2026-10-22)

- `--chain soundcraft` is a secondary, opt-in chain under active evaluation. It does
  not replace the default and should not be promoted to it without a real decision,
  made separately, after the investigation closes. See `Project_Manag/Docs/Investigation/` for findings so far and
  `Project_Manag/Docs/Decisions/processing_Policy.md` for the backend-selection policy.
- `filters.py`'s own compressor and limiter are confirmed slow (roughly 4 seconds of
  processing per minute of audio) and, at a fixed loudness, have measurably less peak
  headroom than either alternative tested. Not yet fixed; see the Investigation docs.

## Voice workflow (2026-12-04)

Chain E is the default `voice` chain since 2026-12-05, with the channel-average downmix and the true-peak limiter; see `Decisions/processing_Policy.md` and `Architecture/audio_Pipeline.md`.

- **Listen once to the real-code default** against the Scratch E you chose: `Scratch/Audio_Comparison/2026-12-05_Default_Check/Compare/index.html`. Same denoise and stages; only the limiter differs. The Scratch limiter changed gain sample by sample, which adds treble (4.5-8.5 kHz +0.8 dB, air +0.3 dB against the new one).
- **Delivery loudness:** -16 LUFS or -14 LUFS for social media is still open. Upload one take unlisted to YouTube and read "Stats for nerds", content loudness; `--target-lufs -14` switches without a code change.
- The classic chain keeps absolute thresholds and a sample-peak limiter; it is kept for comparison only.

## Rust port (2026-12-05)

`Rust/voice_dsp/` holds the voice chain in Rust with DeepFilterNet through libDF; see `Docs/Investigation/Rust_Port/linker_Rust_Port.md`.

- **Decision pending:** replace the Python CLI with a Rust CLI (same commands, `--help`, man page, zsh completion, install with a symlink to the latest build), or keep Python and call the Rust core.
- **Noise removal speed:** libDF's single stream is about 8 to 10 s per minute of audio on the laptop. The parallel path is about 3 s per minute but differs from the stream 49 dB below the voice. Next levers: ONNX Runtime instead of tract, and a listening check of one long parallel file.
- **Memory:** 4.5 GB peak on 30 minutes. Only the two loudness measurements need the whole file, so blockwise processing could bring this far down.
- Python's own compressor loop costs about 1.5 s per minute of audio and Python peaks at 16.4 GB on 30 minutes; a Rust core fixes both.

## Noise model (2026-12-05)

Decided by listening: DPDFNet-8, then a per-recording tone match, then a pause reducer, then chain E without its mud cut; see `Docs/Decisions/noise_Model.md`. Not built yet.

- **Build:** the new chain in Rust (DPDFNet-8 through `hushmic-denoiser`, tone match, pause reducer), checked against the chosen listening version. Then remove DeepFilterNet, PyTorch, libDF and the tract pin.
- **Language check:** run an Arabic recitation take and a German take the same way.

## Compatibility and experiments

- Remove `main.py` after operators no longer need the temporary `python main.py` compatibility path.
- Decide whether historical scripts under `Experiments/` should receive isolated dependency groups and path cleanup. They are preserved but intentionally excluded from the production package.
- DeepFilterNet 0.5.6 builds `deepfilterlib` from source on Python 3.12 because upstream publishes wheels only through Python 3.11. A future upstream wheel can inshallah remove the Rust build-time requirement.
