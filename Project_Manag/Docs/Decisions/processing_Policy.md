# Decisions: Processing, Safety, and Tooling Policy

This file records the implemented contracts that should remain stable across audio and video work. Exact mechanics and DSP values belong to the [audio pipeline](../Architecture/audio_Pipeline.md).

## Explicit operator intent

- A single file can omit the media type; its supported extension selects audio or video processing. Directories require the `audio` or `video` subcommand, which also remains valid for a single file. The CLI does not guess from a mixed directory.
- Denoising is an explicit required choice: `--denoise` or `--no-denoise`.
- Audio input is WAV-only. Lossy MP3 input is intentionally unsupported for the processing master path.
- File discovery is non-recursive.

## Signal policy

- Shared processing operates on normalized float32 samples.
- All enhanced output is mono.
- The shared order is optional DeepFilterNet, high-pass filtering, compression, limiting, then peak normalization.
- The high-pass is a rumble cut only: its stated cutoff is the -3 dB point, and nothing above about 120 Hz is touched, because the chest of the voice (warmth) lives there. A test checks the response. Decided 2026-12-04 after the earlier design was found cutting up to ~200 Hz.
- DeepFilterNet preserves the source sample rate by resampling to the model rate and back.
- Torch and torchaudio are locked together at 2.6.0 from PyTorch's CPU wheel index. This is the newest Python 3.12 pair compatible with DeepFilterNet 0.5.6's `torchaudio.backend` import; the project does not resolve CUDA packages.

## Input level

- Float input above 0 dBFS is valid and is fitted to full scale on read (lossless); integer input cannot exceed full scale. Above +24 dBFS, float input is treated as mis-encoded and fails hard. Decided 2026-12-04, after the CLI refused a real hot new-mic recording as both MP4 and WAV.

## Output safety

- Source deletion is off by default and requires `--delete-source`.
- Every output path is preflighted before processing.
- Existing outputs are never overwritten.
- WAV and video writers finalize through atomic replacement.
- Only `batch.py` may delete a source, and only after its output was finalized successfully.

## Filter backend selection (experimental, 2026-10-22)

- `--filter-backend` chooses the DSP chain that runs after denoising: `python` (default,
  `filters.py`'s own chain) or `soundcraft` (shells out to `soundcraft-cli`, see
  `Project_Manag/Docs/Investigation/Soundcraft/linker_Soundcraft.md`).
- `python` stays the default. Nothing about today's behavior changes unless the flag is
  passed explicitly.
- `soundcraft` is still being evaluated, not promoted. It exists to compare side by side,
  not to replace the default; see `Project_Manag/Live_Working/open_Issues.md` for the
  standing constraint behind this.
- A third option, `src/audio_enhancement/experimental/`, adds six individually toggleable
  stages (corrective/presence/air EQ, de-esser, a gentler compressor, LUFS loudness
  normalization) on top of the Python chain. Same non-promotion rule; not yet exposed as
  CLI flags, see `Project_Manag/Docs/Investigation/experimental_Python_Chain.md`.
- `src/audio_enhancement/experimental/soundcraft_chain.py` renders the same six stages
  through soundcraft-cli's own plugins instead, for a one-off engine comparison only (not
  a CLI flag, not promoted); see `Scratch/Agent_Tasks/dsp_Quality_Review.md` section 4c.

## Tooling

- uv alone manages Python, locking, environments, dependencies, and command execution.
- `.python-version` pins Python 3.12.14.
- `uv.lock` is the reproducible dependency source of truth.
- `main.py` is only a temporary compatibility wrapper; the supported operator interface is `uv run audio-enhance`.
