# Analysis: Measuring Against the Goal

`src/audio_enhancement/analysis/` measures recordings and checks them against the voice-workflow [goal](../Investigation/Voice_Workflow/goal.md). It never changes audio. Two callers use it: the `audio-enhance analyze` command, and comparison scripts that render candidate chains (today `Scratch/Audio_Comparison/render_Workflow_Candidates.py`). Before 2026-12-05 these measurements lived only in Scratch scripts, copied from one script to the next.

## The command

```bash
uv run audio-enhance analyze 1_Edit/voice.wav --reference voice.wav
uv run audio-enhance analyze 1_Edit/*.wav --reference voice.wav --json
```

One row per file: integrated LUFS, true peak (dBTP), loudness range (LU), pause floor (dB), the four bands, and which goal criteria fail. `--reference` is the unprocessed original. Without it, the bands show their level relative to the 300 to 1200 Hz core, and the band criteria (2, 3a, 3b) are skipped. `--target-lufs` and `--ceiling-dbtp` change the delivery target, for example `--target-lufs -14` for a louder platform. Criterion 6 is the owner's listening test, and no number replaces it.

## Real level, not the processing level

Processing fits hot float input down to full scale (see [audio_Pipeline.md](audio_Pipeline.md)). Analysis must not do that, or an original that peaks at +4.3 dBTP would look safe. So both readers have a level-preserving form: `media/audio.py`'s `read_wav_level_preserving` and `media/video.py`'s `read_video_audio_level_preserving`. `read_wav` and `read_video_audio` wrap them and add `fit_float_headroom`. Stereo is mixed to mono the same way the pipeline does it, so the numbers describe what the pipeline processes.

## Files

| File | Measures |
|---|---|
| `source.py` | Loads a WAV or video file as mono float64 at its real level; rejects NaN, infinity and implausible float peaks. |
| `loudness.py` | Integrated loudness (ITU-R BS.1770, pyloudnorm), true peak (4x oversampled), loudness range (3 s short-term, gated, 10th to 95th percentile). |
| `spectrum.py` | Body, presence, sibilance and air, each relative to the core band, over speech frames only (the loudest 40 %). |
| `pauses.py` | Pause floor: 5th percentile of 400 ms RMS windows minus the median. |
| `report.py` | `measure()` for all of the above, the `Goal` with goal.md's pass lines as defaults, `check_goal()` and the JSON shape. |
| `command.py` | The `analyze` arguments and the table. |

A script imports `load_signal` or builds an `AnalysisSignal` from samples it has in memory, then calls `measure` and `check_goal` (or `as_dict` for JSON).

## What is not here yet

- **Stage-by-stage measurement:** running a chain one stage at a time and measuring each change. This is how the high-pass bug was found. It would fit as a way to render versions for the [listening page](comparison.md), which today compares files that already exist.
- **A true-peak limiter:** it processes audio, so it belongs in the pipeline, not here. It is still a Scratch helper until the listening verdict on the proposed chain (see `Live_Working/open_Issues.md`).
