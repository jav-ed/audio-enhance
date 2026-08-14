# Open Issues

This file tracks verified work that remains after the audio and video CLI migration. Completed items belong in the owning architecture or decision document rather than this active list.

## Verification

- Add a small disposable real-video fixture and exercise CFR and VFR output end to end. Unit tests cover strict metadata decisions, but the rebuilt FFmpeg remux path has not yet processed a checked-in representative video.
- Benchmark the compressor and limiter on long recordings. They preserve the established behavior, but real throughput and peak memory have not yet been measured.
- Add an audio-quality comparison procedure for representative speech before changing any DSP parameters.

## Compatibility and experiments

- Remove `main.py` after operators no longer need the temporary `python main.py` compatibility path.
- Decide whether historical scripts under `Experiments/` should receive isolated dependency groups and path cleanup. They are preserved but intentionally excluded from the production package.
- DeepFilterNet 0.5.6 builds `deepfilterlib` from source on Python 3.12 because upstream publishes wheels only through Python 3.11. A future upstream wheel can inshallah remove the Rust build-time requirement.
