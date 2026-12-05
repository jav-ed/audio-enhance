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

## Global command and zsh completion

The [launcher](../../../Shell/audio-enhance) runs this checkout through `uv run --project`, with the locked dependencies and denoise extra. It preserves the caller's working directory, so relative input and output paths refer to the directory where the command is entered. Source edits apply directly; keep the checkout in place or update the installed links after moving it.

From the repository root, install the command for the current user:

```bash
mkdir -p "$HOME/.local/bin"
ln -s "$PWD/Shell/audio-enhance" "$HOME/.local/bin/audio-enhance"
```

`$HOME/.local/bin` must be on `PATH`. For the existing Oh My Zsh setup, install the [completion function](../../../Shell/_audio-enhance) in its custom completion directory:

```bash
mkdir -p "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/completions"
ln -s "$PWD/Shell/_audio-enhance" "${ZSH_CUSTOM:-$HOME/.oh-my-zsh/custom}/completions/_audio-enhance"
```

Open a new terminal, or enable completion in the current zsh session:

```zsh
autoload -Uz _audio-enhance
compdef _audio-enhance audio-enhance
```

Tab completes a single-file path or `audio` / `video` / `analyze` / `compare`, then flags and input paths; after `analyze` or `compare` it offers that command's own flags and several files. `--output` completes directories; selecting `--denoise` or `--no-denoise` excludes the opposite flag from suggestions. Keep the completion function aligned when changing CLI options.

For example, from the directory containing a recording:

```bash
audio-enhance ./0.mp4 --denoise
```

The default output is in that input's `1_Edit` directory. Sources are retained unless `--delete-source` is explicitly passed.

Without `audio` or `video`, the input must be one existing supported file; its extension determines the processing mode. For folders, use `audio-enhance video ./Videos --denoise` or `audio-enhance audio ./Recordings --denoise`. Only the chosen type is processed, without scanning subdirectories. Explicit modes also accept a single file.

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
uv run --extra denoise audio-enhance audio /path/to/recordings --denoise
```

Process videos without denoising:

```bash
uv run audio-enhance video /path/to/videos --no-denoise
```

Choose another output directory:

```bash
uv run --extra denoise audio-enhance audio /path/to/recordings --denoise --output /path/to/output
```

Source deletion is never implicit. Add `--delete-source` only when the finalized output has been independently checked and deletion is intended.

Measure results against the voice-workflow goal, without changing any file:

```bash
uv run audio-enhance analyze /path/to/1_Edit/voice.wav --reference /path/to/voice.wav
```

It prints loudness, true peak, loudness range, pause floor, tonal balance against the original, and which goal criteria fail. `--json` gives the same as JSON. See `Architecture/analysis.md`.

Build a listening page with waveforms for several versions, then open it:

```bash
uv run audio-enhance compare /path/to/1_Edit/a.wav /path/to/1_Edit/b.wav --reference /path/to/voice.wav --out /path/to/Compare
xdg-open /path/to/Compare/index.html
```

See `Architecture/comparison.md`.

## Verify the repository

```bash
uv run python -m unittest discover -s tests -v
uv run pyright
uv run audio-enhance --help
```
