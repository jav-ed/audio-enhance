# Setup: uv Runtime and CLI Usage

uv is the only Python environment and package manager for this project. `.python-version` pins Python 3.12.14, `pyproject.toml` defines the installable CLI and dependency groups, and `uv.lock` fixes the complete resolution.

## Requirements

- uv 0.12.5 or newer.
- A Rust toolchain when installing the denoise extra. DeepFilterNet 0.5.6 permits Python 3.12 but publishes native `deepfilterlib` wheels only through Python 3.11, so uv builds it from source.
- `ffmpeg`, `ffprobe`, and `mediainfo` on `PATH` for video processing.

The PyTorch CPU index is configured in `pyproject.toml`; uv should not resolve CUDA or NVIDIA packages.

## Install

Core WAV and video processing without DeepFilterNet:

```bash
uv sync
```

Full processing with DeepFilterNet:

```bash
uv sync --extra denoise
```

The first denoise run may download the default DeepFilterNet model into its user cache. Missing packages, build tools, or model initialization are hard errors.

## Audacity export contract

Export processing masters as:

- WAV;
- 32-bit float;
- 48,000 Hz when the project already uses 48 kHz;
- mono for a single voice microphone.

Float samples above the normalized `[-1, 1]` range are rejected. Reduce peaks below 0 dBFS in Audacity before export instead of relying on silent normalization during input.

## Run

Process one WAV or a directory of immediate WAV children:

```bash
uv run audio-enhance audio /path/to/recordings --denoise
```

Process videos without denoising:

```bash
uv run audio-enhance video /path/to/videos --no-denoise
```

Choose another output directory:

```bash
uv run audio-enhance audio /path/to/recordings --denoise --output /path/to/output
```

Source deletion is never implicit. Add `--delete-source` only when the finalized output has been independently checked and deletion is intended.

## Verify the repository

```bash
uv run python -m unittest discover -s tests -v
uv run pyright
uv run audio-enhance --help
```
