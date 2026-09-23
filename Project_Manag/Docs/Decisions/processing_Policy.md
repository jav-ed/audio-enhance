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
- DeepFilterNet preserves the source sample rate by resampling to the model rate and back.
- Torch and torchaudio are locked together at 2.6.0 from PyTorch's CPU wheel index. This is the newest Python 3.12 pair compatible with DeepFilterNet 0.5.6's `torchaudio.backend` import; the project does not resolve CUDA packages.

## Output safety

- Source deletion is off by default and requires `--delete-source`.
- Every output path is preflighted before processing.
- Existing outputs are never overwritten.
- WAV and video writers finalize through atomic replacement.
- Only `batch.py` may delete a source, and only after its output was finalized successfully.

## Tooling

- uv alone manages Python, locking, environments, dependencies, and command execution.
- `.python-version` pins Python 3.12.14.
- `uv.lock` is the reproducible dependency source of truth.
- `main.py` is only a temporary compatibility wrapper; the supported operator interface is `uv run audio-enhance`.
