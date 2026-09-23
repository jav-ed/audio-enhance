# Description: Project Overview

Audio Enhancement improves speech in standalone WAV recordings and existing videos. The installable CLI supplies strict audio and video paths that share denoising and DSP behavior while preserving source files unless deletion is explicitly requested.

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
- Optional DeepFilterNet noise removal.
- Fixed speech high-pass, compression, limiting, and normalization.
- Non-destructive operation by default.

## Production and experiments

Importable production code lives only under `src/audio_enhancement/`. Historical metadata scripts, dataset resampling, plots, SciPy trials, and notebooks live under `Experiments/` and are not installed with the CLI.

## Boundaries

- Directory traversal is non-recursive.
- Audio input supports WAV only, not MP3, FLAC, or other delivery formats.
- Output always becomes mono.
- Batch processing is synchronous and file-at-a-time.
- Video processing requires FFmpeg, ffprobe, and MediaInfo on `PATH`.
