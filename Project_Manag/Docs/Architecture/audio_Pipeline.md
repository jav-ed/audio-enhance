# Architecture: Audio Enhancement Pipeline

`audio-enhance` is a Rust CLI (`Rust/audio_enhance/`) on top of the `voice_dsp` library (`Rust/voice_dsp/`), which holds the voice chain. It replaced the Python CLI on 2026-12-05; the Python code is in git history before that commit. A single file picks its mode from its extension; folders need an explicit `audio` or `video` command. Every batch is checked completely before the model loads or any output is written, then each file runs through the same mono pipeline.

## Command and batch flow

1. `cli.rs` parses the arguments (clap). Without a subcommand the input is one file; `audio` and `video` also take a folder. Exactly one of `--denoise` or `--no-denoise` is required; `--fast` and `--model` only go with `--denoise`.
2. `media/discovery.rs` validates the input and scans only the folder's direct children. Audio accepts `.wav`; video accepts `.avi`, `.flv`, `.mkv`, `.mov`, `.mp4` and `.wmv`.
3. `enhance/mod.rs` probes every video first, plans every output (`1_Edit/` beside the input by default, or `--output`), and rejects collisions, outputs that are sources, and outputs that already exist.
4. With `--denoise`, `model.rs` finds the model file and `enhance/pipeline.rs` loads it once for the batch; the denoiser checks its SHA-256 first.
5. Each file is read to mono f32, run through the pipeline, and written to a hidden temporary file that is renamed into place only when it is complete.
6. The source is deleted only with `--delete-source`, and only after its output was renamed into place.

## Shared audio contract

All media becomes mono f32 at the file's sample rate before processing:

- WAV integers map to [-1, 1] by the format's largest magnitude; float stays at its stored level.
- Two channels are averaged (`voice_dsp::wav::mix_to_mono`); more than two is a hard error. FFmpeg's own `-ac 1` is not used: it sums at -3 dB each and made dual-mono camera audio 3 dB hotter.
- Float input above 0 dBFS (a float WAV or hot AAC) is scaled down exactly to full scale by `fit_headroom`. In float that is not clipping, and every chain re-targets the level afterwards. Peaks above +24 dBFS, NaN and infinity are hard errors, because they point to mis-encoded data.

## The voice chain

`voice_dsp` holds every value with its reason (`voice_chain.rs`, `denoise.rs`, `restore/`). Chosen by listening on 2026-12-05, see [Noise model decision](../Decisions/noise_Model.md):

1. Working level: -23 LUFS, so each threshold below means the same for a quiet or a hot take.
2. With `--denoise`: DPDFNet-8 (`--fast`: DPDFNet-2) through `hushmic-denoiser` on ONNX Runtime, attenuation capped at 18 dB. A take of 2 minutes or more runs as 2 parallel segments with 30 s of warm-up each.
3. With `--denoise`: tone match (DPDFNet dulls the voice above 600 Hz; the take gets its own spectrum back, ±8 dB at most), then the pause reducer (pauses 10 dB down).
4. Butterworth high-pass, order 2, 70 Hz: rumble only.
5. Compressor: -24 dB threshold, 2.5:1, 10 dB knee, 12 ms attack, 120 ms release.
6. De-esser: 4.5 to 8.5 kHz, -36 dB threshold, 4:1.
7. Presence 3.2 kHz +2.5 dB (Q 0.8) and an air shelf at 10 kHz +2 dB.
8. Delivery: -16 LUFS (`--target-lufs` changes it), then a true-peak limiter to -1 dBTP that detects peaks on the 4x oversampled signal.

DPDFNet runs at 48 kHz only. A video is decoded straight at 48 kHz when denoising, because its audio is re-encoded anyway. A WAV at another rate fails with the FFmpeg command to convert it.

## Media adapters

### WAV

`hound` reads signed PCM and 32-bit float WAV. The output is always mono 32-bit float at the input's rate (`media/wav.rs`).

### Video

`media/video.rs` requires a video and an audio stream from ffprobe, and an explicit CFR or VFR from MediaInfo. FFmpeg decodes the first audio stream in its native channels. The output copies the first video stream untouched and encodes the enhanced mono track with the source's codec at the source's bit rate (measured from the packets when the container does not report it, as in MKV). FFmpeg's mono AAC default of about 70 kbps dulled the voice and its overshoot broke the -1 dBTP ceiling. VFR input is written as MKV; CFR keeps its container.

## Module ownership

`Rust/audio_enhance/src/`:

| Path | Responsibility |
|---|---|
| `main.rs` | Dispatch and the `error:` line with exit code 1. |
| `cli.rs` | Arguments, help text, completions, man pages. |
| `error.rs` | The one error type; every failure says what to change. |
| `model.rs` | Where the model files live (`$XDG_DATA_HOME/audio-enhance/models`). |
| `enhance/` | Batch planning, per-file runs, source deletion (`mod.rs`); the chain's order (`pipeline.rs`). |
| `media/` | Discovery and output checks, WAV writing, video probing, decoding and remuxing, running FFmpeg, atomic renames. |
| `analyze/` | Measurement only: `audio-enhance analyze` and the goal checks. See [analysis.md](analysis.md). |
| `compare/` | The listening page, built on `analyze/`. See [comparison.md](comparison.md). |
| `install.sh` | Build, versioned install with the symlink, models, man pages, completion. See [Setup](../Setup/local_Setup.md). |

`Rust/voice_dsp/src/`: the chain itself (`voice_chain.rs`, `denoise.rs`, `restore/`, `spectral/`, `filters/`, `dynamics/`, `loudness.rs`, `true_peak.rs`, `wav.rs`). Its `voice-chain` binary runs one WAV and prints each step's time, for benchmarks.

`Experiments/` holds historical Python notebooks and scripts, outside the CLI.
