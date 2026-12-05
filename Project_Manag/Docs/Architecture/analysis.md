# Analysis: Measuring Against the Goal

`Rust/audio_enhance/src/analyze/` measures recordings and checks them against the voice-workflow [goal](../Investigation/Voice_Workflow/goal.md). It never changes audio. Two callers use it: the `audio-enhance analyze` command and the [listening page](comparison.md). It is a port of the Python `analysis/` module and gives the same numbers: on 2026-12-05 the largest difference over three files was 7e-14, and every goal check agreed.

## The command

```bash
audio-enhance analyze 1_Edit/voice.wav --reference voice.wav
audio-enhance analyze 1_Edit/*.wav --reference voice.wav --json
```

One row per file: integrated LUFS, true peak (dBTP), loudness range (LU), pause floor (dB), the four bands, and which goal criteria fail. `--reference` is the unprocessed original. Without it, the bands show their level relative to the 300 to 1200 Hz core, and the band criteria (2, 3a, 3b) are skipped. `--target-lufs` and `--ceiling-dbtp` change the delivery target, for example `--target-lufs -14` for a louder platform. Criterion 6 is the owner's listening test, and no number replaces it.

## Real level, not the processing level

Processing fits hot float input down to full scale (see [audio_Pipeline.md](audio_Pipeline.md)). Analysis must not do that, or an original that peaks at +4.3 dBTP would look safe. So analysis reads through `media/signal.rs`, which keeps the stored level (`voice_dsp::wav::read_mono_level_preserving` for WAV, FFmpeg's float output for video); processing adds `fit_headroom` on top. Stereo is mixed to mono the same way the pipeline does it, so the numbers describe what the pipeline processes.

## Files

| File | Measures |
|---|---|
| `mod.rs` | The `analyze` arguments, loading each file through `media/signal.rs`, the table and the JSON document. |
| `report.rs` | `measure()`: integrated loudness (BS.1770, `voice_dsp::loudness`), true peak (4x oversampled), plus the two files below. The `Goal` with goal.md's pass lines, `check_goal()` and the JSON shape. |
| `levels.rs` | Loudness range (3 s short-term, gated, 10th to 95th percentile) and pause floor (5th percentile of 400 ms RMS windows minus the median), with NumPy's linear percentiles. |
| `spectrum.rs` | Body, presence, sibilance and air, each relative to the 300 to 1200 Hz core, over speech frames only (the loudest 40 %), framed like SciPy's `stft`. |

## What is not here yet

- **Stage-by-stage measurement:** running a chain one stage at a time and measuring each change. This is how the high-pass bug was found. It would fit as a way to render versions for the [listening page](comparison.md), which today compares files that already exist.
