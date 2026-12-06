# Open Issues

This file tracks verified work that remains. Completed items belong in the owning architecture or decision document rather than this active list.

## Listening checks (2026-12-05)

The Rust CLI replaced the Python one on 2026-12-05 (`Docs/Architecture/audio_Pipeline.md`). Its default output on the Lvl_0 take is byte-identical to the Rust render checked against the approved Python chain (53 dB below the signal, `Docs/Investigation/Rust_Port/parity.md`). The owner listened to it and to `--fast` on 2026-12-05 and heard no big difference between them.

- **Long takes:** from 2 minutes on, DPDFNet runs as 2 parallel segments with 30 s of warm-up; listen once to a long take around its middle, where the segments join.
- **Delivery loudness:** -16 LUFS or -14 LUFS for social media is still open. Upload one take unlisted to YouTube and read "Stats for nerds", content loudness; `--target-lufs -14` switches without a code change.

## Media

- A CFR video has not been run end to end through the Rust CLI yet; a VFR one (Lvl_0.mp4 to MKV) has, with the goal passing.
- A WAV that is not 48 kHz fails with `--denoise` and prints the FFmpeg command to convert it. If such files turn up often, resampling inside the CLI would need its own decision.

## Languages and apps

- **Language check:** run a German take through `audio-enhance --denoise` and listen. Quran recitation was tested on 2026-12-07 and fails: the model fades held sounds (`Docs/Investigation/Noise_Model/recitation_Test.md`).
- **Quran app:** the chain does not suit recitations, so it does not go into the app for them. Cleaning old recitations would need its own research (hiss profile, hum notch, a singing model), only if the owner wants it.

## Speed

About 3 minutes per 10 minutes of audio with DPDFNet-8, 90 s with `--fast`. HushMic's native engine would halve the CPU but changes the sound by 35 to 39 dB; only with a listening check. See `Docs/Investigation/Rust_Port/benchmark.md`.

## Experiments

`Experiments/` holds historical Python scripts and notebooks. Since the Python package and its uv environment went (2026-12-05), they have no environment of their own; give them one only if they are needed again.
