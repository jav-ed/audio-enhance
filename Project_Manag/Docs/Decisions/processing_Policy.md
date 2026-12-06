# Decisions: Processing, Safety, and Tooling Policy

This file records the implemented contracts that should remain stable across audio and video work. Exact mechanics and DSP values belong to the [audio pipeline](../Architecture/audio_Pipeline.md).

## Explicit operator intent

- A single file can omit the media type; its supported extension selects audio or video processing. Directories require the `audio` or `video` subcommand, which also remains valid for a single file. The CLI does not guess from a mixed directory.
- Denoising is an explicit required choice: `--denoise` or `--no-denoise`.
- Audio input is WAV-only. Lossy MP3 input is intentionally unsupported for the processing master path.
- File discovery is non-recursive.

## Signal policy

- Shared processing operates on mono f32 samples.
- All enhanced output is mono.
- One chain, the voice chain: one working level (-23 LUFS); with `--denoise`, DPDFNet capped at 18 dB, tone match and the pause reducer; then high-pass, compression, de-esser, presence and air EQ, -16 LUFS and a -1 dBTP true-peak limit. Chosen by listening on 2026-12-05, see [Noise model decision](noise_Model.md).
- Stereo input is mixed to mono by averaging the channels, for WAV and video alike. FFmpeg's `-ac 1` is not used: it sums at -3 dB each, which made dual-mono camera audio 3 dB hotter. Decided 2026-12-05.
- The high-pass is a rumble cut only: its stated cutoff is the -3 dB point, and nothing above about 120 Hz is touched, because the chest of the voice (warmth) lives there. A test checks the response. Decided 2026-12-04 after the earlier design was found cutting up to ~200 Hz.
- Denoising needs 48 kHz. A video's audio is decoded at 48 kHz for it (it is re-encoded anyway); a WAV at another rate fails with the command to convert it, instead of being resampled silently.
- Noise removal runs on the CPU. The MX550 GPU was measured far slower, see `Investigation/Rust_Port/benchmark.md`.
- The model file must match its pinned SHA-256; another file fails instead of changing the sound.

## Input level

- Float input above 0 dBFS is valid and is fitted to full scale on read (lossless); integer input cannot exceed full scale. Above +24 dBFS, float input is treated as mis-encoded and fails hard. Decided 2026-12-04, after the CLI refused a real hot new-mic recording as both MP4 and WAV.

## Output safety

- Source deletion is off by default and requires `--delete-source`.
- Every output path is preflighted before processing.
- Existing outputs are never overwritten.
- WAV and video writers finalize through atomic replacement.
- Only `enhance/mod.rs` may delete a source, and only after its output was finalized successfully.

## Chain and models (2026-12-05)

- One chain. The Python CLI's `--chain` with `classic` (the former default) and `soundcraft` (experimental) went with the Python code on 2026-12-05; both are in git history, and SoundCraft's evaluation stays in `Investigation/Soundcraft/`.
- `--denoise` uses DPDFNet-8; `--fast` uses DPDFNet-2, 2 to 3 times faster; by ear the owner heard no big difference (2026-12-05). Both share the rest of the chain.
- The voice chain delivers at -16 LUFS with a -1 dBTP true-peak ceiling; `--target-lufs` changes the loudness (for example -14).
- Video audio is re-encoded in the source's codec at the source's bit rate: FFmpeg's default for mono AAC (about 70 kbps) dulled the voice and its overshoot broke the -1 dBTP ceiling.

## Speech only (2026-12-07)

- The chain is for a speaking voice. Quran recitation (and singing) gets no processing from it: DPDFNet fades every held sound while it is still held, and the owner heard that as terrible on three old recitations. The evidence is in [Recitation test](../Investigation/Noise_Model/recitation_Test.md). For recordings that only differ in loudness, one fixed gain per recording is the answer, never a compressor.

## Tooling

- The CLI is Rust (`Rust/audio_enhance/`) on the `voice_dsp` library; it replaced the Python CLI on 2026-12-05, which removed uv, PyTorch and DeepFilterNet 3 from the project.
- `Rust/Cargo.lock` fixes the dependencies; `hushmic-denoiser` is pinned to its git tag, `ort` to the exact version it needs.
- `Rust/audio_enhance/install.sh` installs and updates: a versioned copy, a symlink to the latest, the models with their checksums, man pages and zsh completion.
