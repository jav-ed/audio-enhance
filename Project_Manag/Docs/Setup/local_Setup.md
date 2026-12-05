# Setup: Install, Update and Use audio-enhance

`audio-enhance` is a Rust binary. One script builds it, installs it as a versioned copy with a symlink to the latest, downloads the two DPDFNet models once and checks their SHA-256, and writes the man pages and the zsh completion. Updating is the same script after a `git pull`.

## Requirements

- A Rust toolchain (`cargo`), `git`, `curl` and `sha256sum`.
- For videos: `ffmpeg`, `ffprobe` and `mediainfo` on `PATH`.
- Nothing else: ONNX Runtime is linked into the binary at build time (`ort`'s `download-binaries`), so no system library is needed.

## Install and update

From the repository root:

```bash
Rust/audio_enhance/install.sh
```

It does, in order:

1. `cargo build --release --locked` of `Rust/audio_enhance`.
2. Copies the binary to `~/.local/share/audio-enhance/versions/<version>-<commit>/` and points `~/.local/bin/audio-enhance` at it. A build with uncommitted changes gets a timestamp in its folder name. The 3 newest versions stay for rollback; older ones are removed.
3. Downloads `dpdfnet8_48khz_hr.onnx` and `dpdfnet2_48khz_hr.onnx` (Ceva's Hugging Face repository, pinned to one commit) into `~/.local/share/audio-enhance/models/`, only if they are missing, and checks each SHA-256. A wrong file stops the install.
4. Writes the man pages to `~/.local/share/man/man1/` and the zsh completion to Oh My Zsh's `custom/completions/` (or `~/.local/share/zsh/site-functions/`, printing the `fpath` line to add).

`$XDG_DATA_HOME` replaces `~/.local/share` when set. `~/.local/bin` must be on `PATH`. Open a new terminal for the completion.

To update: `git pull`, then run the script again. To roll back, point the symlink at an older version:

```bash
ls ~/.local/share/audio-enhance/versions/
ln -sfn ~/.local/share/audio-enhance/versions/<folder>/audio-enhance ~/.local/bin/audio-enhance
```

The checksums and URLs live in one place, `Rust/voice_dsp/src/denoise.rs` (`Model`); the script reads them from the binary (`audio-enhance models`, a hidden command).

## Use

```bash
audio-enhance ./voice.wav --denoise
audio-enhance ./0.mp4 --denoise --fast
audio-enhance video ./Videos --denoise
audio-enhance audio ./Recordings --no-denoise --output ./Done
```

- Without `audio` or `video`, the input must be one existing supported file; its extension picks the mode. Folders need `audio` (WAV files) or `video` (videos); subfolders are not scanned.
- `--denoise` or `--no-denoise` is required. `--fast` uses DPDFNet-2, 2 to 3 times faster than DPDFNet-8 (10 minutes in 90 s instead of about 3 minutes); see [Noise model decision](../Decisions/noise_Model.md).
- Output goes to `1_Edit/` beside the input unless `--output` is given. Existing outputs are never overwritten. Sources stay unless `--delete-source` is given.
- `--target-lufs -14` delivers louder, for example for a platform that plays at -14 LUFS.
- Denoising needs 48 kHz audio. Videos are decoded at 48 kHz automatically; a WAV at another rate fails with the FFmpeg command to convert it.

Measure results against the voice-workflow goal, without changing any file ([analysis.md](../Architecture/analysis.md)):

```bash
audio-enhance analyze 1_Edit/voice.wav --reference voice.wav
```

Build a listening page for several versions, then open it ([comparison.md](../Architecture/comparison.md)):

```bash
audio-enhance compare 1_Edit/a.wav 1_Edit/b.wav --reference voice.wav --out Compare
xdg-open Compare/index.html
```

Help: `audio-enhance --help` (and `audio-enhance <command> --help`), or `man audio-enhance`, `man audio-enhance-analyze`, and so on.

## Recording and Audacity export

Record at gain 0 with the microphone pointed at the mouth ([gain levels](../Investigation/Voice_Workflow/gain_Levels.md)). Export processing masters as WAV, 32-bit float, 48,000 Hz, mono for a single voice microphone.

## Verify the repository

```bash
cargo clippy --release --workspace --manifest-path Rust/Cargo.toml
cargo test --release --workspace --manifest-path Rust/Cargo.toml
audio-enhance --help
```
