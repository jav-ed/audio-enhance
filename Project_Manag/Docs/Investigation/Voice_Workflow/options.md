# Voice Workflow: Options and Recommendation

What we have, what is missing against the [goal](goal.md), the options that differ in kind, and the recommended direction. The decision itself comes after the owner's listening test. Its result goes into [Results](results.md), and a decision is recorded in `Project_Manag/Docs/Decisions/` only once it is made.

## What we have (2026-12-04)

- **Default chain** (`filters.py`): DeepFilterNet at full strength, 80 Hz high-pass (a true 80 Hz since the 2026-12-04 fix), 4:1 compressor at an absolute -10 dBFS, sample-peak limiter, peak-normalize to -1 dBFS. No EQ, no de-esser, no loudness target.
- **Experimental stages** (`experimental/`): mud cut, presence, air, de-esser, gentler compressor, LUFS normalize. Tested and opt-in; the 66-variant toggle page from 2026-10-22 has no recorded listening verdict yet.
- **SoundCraft backend** (`soundcraft.py`, then `--filter-backend soundcraft`, now `--chain soundcraft`): high-pass, de-esser, compressor and maximizer through `soundcraft-cli` v0.21.0, judged good on 2026-10-22.

## What is missing against the goal

| Goal point | Gap |
|---|---|
| 1 Clean | Denoise strength is fixed at full; no way to keep it gentle. |
| 2 Warm / 3 Clear | The default has no EQ at all, yet the [diagnosis](diagnosis.md) shows that tone (boomy, dark) is the main problem. |
| 4 Even | Dynamics thresholds are absolute, so behavior depends on how loud the recording happens to be. |
| 5 Level | The default peak-normalizes, so loudness varies per file; nothing guards true peak. |
| 6 Same person | No listening verdict recorded yet for any chain other than the 2026-10-22 one. |

## Options

1. **Keep the default.** No work. Fails goal points 2, 3 and 5 by design: no tone shaping, no loudness target.
2. **Promote the 2026-10-22 experimental all-six chain.** Little work: the code exists. It keeps the absolute thresholds and the full-strength denoise, and its EQ values were picked from general male-voice ranges, not from a diagnosis of this recording.
3. **SoundCraft chain, extended.** Rebuild the full chain on SoundCraft's plugins (`channel_strip`, `de_esser`, `eq_7band`, a light `saturator` for warmth), keeping DeepFilterNet in front and a Python LUFS and true-peak tail. Good DSP, but it adds a fast-moving pre-alpha binary to the critical path, it still lacks a true-peak ceiling (#1443) and a LUFS target (#873), and the 2026-10-23 A/B measured its de-esser darkening the whole top end.
4. **Diagnosis-driven Python chain ("voice master").** Gain-stage to -23 LUFS first, DeepFilterNet capped at 18 dB of attenuation, 70 Hz high-pass, mud cut at 260 Hz, gentle 2.5:1 leveling compression, de-esser, presence lift at 3.2 kHz, air shelf at 10 kHz, then -16 LUFS and a -1 dBTP true-peak ceiling. It reuses the existing, tested `experimental/` modules, with new parameters and a new order. Fixes every gap in the table, needs no new dependency, and every setting traces back to a measured problem.
5. **Add generative restoration** (Resemble Enhance, the CrispVoice way). It solves a problem we do not have: our recording has full bandwidth to 19.5 kHz. It is slow on CPU and risks a synthetic sound. Not now; reconsider only for a poor source such as a phone or Zoom recording.
6. **Hosted service as the workflow** (Auphonic, Adobe Podcast Enhance). Very good results without work, but it means uploading every recording, paying per hour, and depending on a vendor. Better used once as a **reference to beat** in a blind comparison than as the workflow.

## Recommendation

**Option 4**, with option 6 as an optional benchmark. It is the only option that is built from a diagnosis of our own recording instead of general ranges, and that checks every goal criterion in code. A light saturator (from option 3) is the first thing to try if the listening test finds option 4 "clean but not warm enough".

Once the listening test agrees, the candidate moves out of the Scratch render script into real code: a named preset or a `--profile` beside today's default, following the standing non-promotion rule in `Project_Manag/Live_Working/open_Issues.md`. It also needs a real oversampled true-peak limiter in `filters.py` in place of the render script's iterate-until-under loop.

Done 2026-12-05, and the owner chose to make it the default rather than a profile beside it: `--chain voice` (`voice_chain.py`), with the limiter in `stages/true_peak.py`.

## Open questions for the owner

- Where does this audio go mainly: video (YouTube), podcast platforms, or both? -16 LUFS suits both; broadcast would need -23.
- Which variant from the 2026-10-22 toggle page sounded good, if any? That verdict was never recorded.
