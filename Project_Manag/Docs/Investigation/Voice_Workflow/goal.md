# Voice Workflow: Goal and Success Criteria

What "optimize a recording" means for this project, stated so that every candidate chain can be checked against it, with a pass or a fail. The general background (which stages exist in voice processing and why) is in `Project_Manag/Docs/Descr/voice_Enhancement_Definition.md`. This page holds the concrete target only.

## The goal

One command takes a spoken-word recording (one speaker, our microphone, a normal room) and returns a file that a listener **wants to keep listening to**:

1. **Clean:** no hiss or room noise in the pauses, and no "watery" or robotic artifacts from the denoiser.
2. **Warm:** the chest and body of the voice (roughly 80 to 300 Hz) stay. Thin or tinny counts as a failure, even when the result is cleaner.
3. **Clear and crisp:** consonants and words are easy to follow (presence, 2 to 5 kHz), with some openness on top (air, 8 to 12 kHz). Harsh or lisping "s" sounds count as a failure.
4. **Even:** quiet and loud sentences are close in level, so the listener never reaches for the volume control.
5. **Right level for publishing:** integrated loudness at the delivery target, and no clipping anywhere, including inter-sample peaks after encoding.
6. **Still the same person:** restraint over effect. The goal is to fix the recording's flaws, not to apply a "radio voice".

## Success criteria

Points 1 to 5 can be measured. Band changes under 0.5 dB count as unchanged (measurement noise). `audio-enhance analyze FILE --reference ORIGINAL` checks criteria 1 to 5 with exactly these measures and pass lines (see `Architecture/analysis.md`). Point 6, and the final word on all of them, is a listening test by the owner. When the numbers and the ears disagree, the ears win; both earlier prior-art projects found the same (see the definition doc).

| # | Criterion | Measure | Pass |
|---|---|---|---|
| 1 | Clean pauses | 5th percentile of 400 ms RMS minus the median (pause floor) | at least 45 dB below the speech median |
| 2 | Warmth kept | 80 to 300 Hz band relative to the 300 to 1200 Hz core, change against the original | no more than 3 dB lower than the original; a deliberate mud cut may lower it slightly |
| 3a | Clarity | 2 to 5 kHz band relative to the core, change against the original | raised; the source sits very low here (see [Diagnosis](diagnosis.md)) |
| 3b | No harsh sibilance | 5 to 8 kHz band, change against the original | not raised by more than the presence boost |
| 4 | Even level | Loudness range (LRA-style, 3 s short-term, 10th to 95th percentile) | 8 LU or less |
| 5a | Loudness | Integrated loudness (ITU-R BS.1770) | -16 LUFS, plus or minus 0.5 |
| 5b | No clipping | True peak, 4x oversampled | -1.0 dBTP or lower |
| 6 | Wants to listen | Owner listening test, loudness-matched against the other candidates | preferred, or tied with the best |

## Delivery target

-16 LUFS integrated, -1 dBTP: the common target for spoken word on podcast platforms and for voice in online video. Apple Podcasts recommends about -16. YouTube normalizes to about -14 but only turns louder files down, so a -16 file plays back unchanged there. Check a platform's current spec before you change the target. A stricter target (EBU R128 broadcast, -23) is one parameter away. Whether this audio is mainly for video or for podcasts is still open (see [Options](options.md)).
