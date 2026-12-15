# Description: Project Overview

Audio Enhancement improves speech in standalone WAV recordings and existing videos. The `audio-enhance` CLI (Rust) supplies strict audio and video paths that share one voice chain while preserving source files unless deletion is explicitly requested.

## Supported workflows

| Command | Input | Output |
|---|---|---|
| `audio-enhance FILE` | Exactly one supported WAV or video file | Output selected by the input extension |
| `audio-enhance audio` | One WAV or immediate WAV files in a directory | Mono 32-bit float WAV files |
| `audio-enhance video` | One supported video or immediate videos in a directory | Copied video stream plus enhanced mono audio |

All forms require an explicit denoise choice. Directories require `audio` or `video`; unrelated files and subdirectories are skipped. Outputs go to an adjacent `1_Edit/` directory unless `--output` supplies another location.

## Primary scope

- Strict input discovery and full-batch output preflight.
- Lossless WAV master processing.
- FFmpeg-backed video audio extraction and remuxing.
- Mono conversion.
- Optional DPDFNet noise removal (DPDFNet-8, or DPDFNet-2 with `--fast`), with the voice's tone restored.
- The [Natural chain](../Decisions/natural.md) cuts rumble, lowers pauses on denoised takes and applies compression, de-essing, EQ and delivery levels.
- Measuring files against the voice goal (`analyze`) and listening pages (`compare`).
- Non-destructive operation by default.

## Code

The `voice_dsp` library and `audio_enhance` CLI live under `Rust/`. The `Browser/` engine uses the same library through WebAssembly. The Python CLI that came before (until 2026-12-05) and the early Python experiments (metadata scripts, dataset resampling, plots, SciPy trials and notebooks, removed 2026-12-07) are in git history.

## Boundaries

- Directory traversal is non-recursive.
- Audio input supports WAV only, not MP3, FLAC, or other delivery formats.
- Output always becomes mono.
- Batch processing is synchronous and file-at-a-time.
- Video processing requires FFmpeg, ffprobe, and MediaInfo on `PATH`.
