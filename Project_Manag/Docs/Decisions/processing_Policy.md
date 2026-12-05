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
- The default voice chain's order: set one working level (-23 LUFS), optional DeepFilterNet capped at 18 dB, high-pass, mud cut, compression, de-esser, presence and air EQ, then -16 LUFS and a -1 dBTP true-peak limit. The classic chain's order: optional DeepFilterNet, high-pass, compression, limiting, then peak normalization.
- Stereo input is mixed to mono by averaging the channels, for WAV and video alike. FFmpeg's `-ac 1` is not used: it sums at -3 dB each, which made dual-mono camera audio 3 dB hotter. Decided 2026-12-05.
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

## Chain selection (2026-12-05)

- `--chain` chooses the processing chain. `voice` is the default since 2026-12-05: chain E
  of the voice workflow, chosen by the owner in a blind listening test over B
  (`Project_Manag/Docs/Investigation/Voice_Workflow/results.md`). Its values and the
  reason for each are in `src/audio_enhancement/voice_chain.py`; the flow is in
  `Project_Manag/Docs/Architecture/audio_Pipeline.md`.
- The voice chain delivers at -16 LUFS with a -1 dBTP true-peak ceiling.
  `--target-lufs` changes the loudness (for example -14) and is refused with any other
  chain, which has no loudness target.
- `classic` is the former default (`filters.py`'s chain, peak-normalized to -1 dBFS),
  kept to compare against and for any recording the voice chain does not suit.
- `soundcraft` shells out to `soundcraft-cli` and stays experimental, not promoted; see
  `Project_Manag/Docs/Investigation/Soundcraft/linker_Soundcraft.md`.
- `src/audio_enhancement/experimental/` keeps the toggleable research chain and its
  SoundCraft twin for engine comparisons; neither is a CLI option. The stages the voice
  chain uses moved out of it into `src/audio_enhancement/stages/`.
- Video audio is re-encoded at 256 kbps in the source's codec: FFmpeg's default for mono
  AAC (about 70 kbps) dulled the voice and its overshoot broke the -1 dBTP ceiling.

## Tooling

- uv alone manages Python, locking, environments, dependencies, and command execution.
- `.python-version` pins Python 3.12.14.
- `uv.lock` is the reproducible dependency source of truth.
- `main.py` is only a temporary compatibility wrapper; the supported operator interface is `uv run audio-enhance`.
