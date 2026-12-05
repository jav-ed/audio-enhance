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
- Optional DPDFNet noise removal (DPDFNet-8, or DPDFNet-2 with `--fast`), with the voice's tone restored and the pauses lowered.
- The voice chain: rumble cut, compression, de-esser, presence and air, -16 LUFS, -1 dBTP.
- Measuring files against the voice goal (`analyze`) and listening pages (`compare`).
- Non-destructive operation by default.

## Production and experiments

Production code lives under `Rust/`: the `voice_dsp` library and the `audio_enhance` CLI. Historical metadata scripts, dataset resampling, plots, SciPy trials, and notebooks live under `Experiments/` and are not part of the CLI. The Python CLI that came before (until 2026-12-05) is in git history.

## Boundaries

- Directory traversal is non-recursive.
- Audio input supports WAV only, not MP3, FLAC, or other delivery formats.
- Output always becomes mono.
- Batch processing is synchronous and file-at-a-time.
- Video processing requires FFmpeg, ffprobe, and MediaInfo on `PATH`.
