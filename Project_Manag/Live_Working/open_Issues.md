# Open Issues

This file tracks verified work that remains. Completed items belong in the owning architecture or decision document rather than this active list.

## Listening checks (2026-12-05)

The Rust CLI replaced the Python one on 2026-12-05 (`Docs/Architecture/audio_Pipeline.md`). Its default output on the Lvl_0 take is byte-identical to the Rust render checked against the approved Python chain (53 dB below the signal, `Docs/Investigation/Rust_Port/parity.md`); no one has listened to it yet.

- **`--fast` (DPDFNet-2):** listen against the default on Lvl_0 before relying on it. Measured: 5.0 s against 12.9 s, pauses -53.7 against -55.4 dB, air +1.5 against +0.3 dB (a little more hiss or brightness kept), every goal check passes. Files for Audacity: `Scratch/Cli_Test/Listen_Lvl_0/` (1_Original, 2_DPDFNet8_Default, 3_DPDFNet2_Fast); loudness-matched page: `Scratch/Cli_Test/Compare/index.html`.
- **Long takes:** from 2 minutes on, DPDFNet runs as 2 parallel segments with 30 s of warm-up; listen once to a long take around its middle, where the segments join.
- **Delivery loudness:** -16 LUFS or -14 LUFS for social media is still open. Upload one take unlisted to YouTube and read "Stats for nerds", content loudness; `--target-lufs -14` switches without a code change.

## Media

- A CFR video has not been run end to end through the Rust CLI yet; a VFR one (Lvl_0.mp4 to MKV) has, with the goal passing.
- A WAV that is not 48 kHz fails with `--denoise` and prints the FFmpeg command to convert it. If such files turn up often, resampling inside the CLI would need its own decision.

## Languages and apps

- **Language check:** run an Arabic recitation take and a German take through `audio-enhance --denoise` and listen.
- **Quran app (Android):** sherpa-onnx with DPDFNet-2 48 kHz is the candidate; `voice_dsp` is a library so the rest of the chain can follow. See `Docs/Investigation/Rust_Port/runtimes.md`.

## Speed

About 3 minutes per 10 minutes of audio with DPDFNet-8, 90 s with `--fast`. HushMic's native engine would halve the CPU but changes the sound by 35 to 39 dB; only with a listening check. See `Docs/Investigation/Rust_Port/benchmark.md`.

## Experiments

`Experiments/` holds historical Python scripts and notebooks. Since the Python package and its uv environment went (2026-12-05), they have no environment of their own; give them one only if they are needed again.
