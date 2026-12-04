# Open Issues

This file tracks verified work that remains after the audio and video CLI migration. Completed items belong in the owning architecture or decision document rather than this active list.

## Verification

- Add a small disposable real-video fixture and exercise CFR and VFR output end to end. Unit tests cover strict metadata decisions, but the rebuilt FFmpeg remux path has not yet processed a checked-in representative video.
- Benchmark the compressor and limiter on long recordings. They preserve the established behavior, but real throughput and peak memory have not yet been measured.
- Add an audio-quality comparison procedure for representative speech before changing any DSP parameters.

## DSP quality investigation (in progress, 2026-10-22)

- `--filter-backend soundcraft` is a secondary, opt-in chain under active evaluation
  against `filters.py`'s default. It does not replace the default and should not be
  promoted to it without a real decision, made separately, after the investigation
  closes. See `Project_Manag/Docs/Investigation/` for findings so far and
  `Project_Manag/Docs/Decisions/processing_Policy.md` for the backend-selection policy.
- `filters.py`'s own compressor and limiter are confirmed slow (roughly 4 seconds of
  processing per minute of audio) and, at a fixed loudness, have measurably less peak
  headroom than either alternative tested. Not yet fixed; see the Investigation docs.

## Voice workflow (2026-12-04)

- **Listening verdict pending** on the five candidates in `Scratch/Audio_Comparison/2026-12-04_Workflow/index.html`. Record it in `Project_Manag/Docs/Investigation/Voice_Workflow/results.md`.
- **True peak:** the default and experimental chains peak-normalize or limit on sample peaks and measure +0.4 and +0.9 dBTP. Needs an oversampled true-peak limiter in `filters.py`.
- **Level-dependent dynamics:** compressor and de-esser thresholds are absolute. Gain-stage to a working loudness before dynamics.
- If the proposed chain is chosen: move it from the Scratch render script into real code as a named profile beside the default, with tests.

## Compatibility and experiments

- Remove `main.py` after operators no longer need the temporary `python main.py` compatibility path.
- Decide whether historical scripts under `Experiments/` should receive isolated dependency groups and path cleanup. They are preserved but intentionally excluded from the production package.
- DeepFilterNet 0.5.6 builds `deepfilterlib` from source on Python 3.12 because upstream publishes wheels only through Python 3.11. A future upstream wheel can inshallah remove the Rust build-time requirement.
