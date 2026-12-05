# Voice Workflow: Results (2026-12-04)

The five candidates measured against the [goal](goal.md)'s criteria, the problems the measurements exposed in our own chain, and the listening verdict (2026-12-05: E). The files are rendered by `Scratch/Audio_Comparison/render_Workflow_Candidates.py` into `Scratch/Audio_Comparison/2026-12-04_Workflow/`. Its `Compare/index.html` is the listening page, built by `audio-enhance compare` since 2026-12-05: a shared player that switches candidates at the same position, the waveform and loudness over time of each, a blind mode, and the scorecard below. The hand-written `index.html` beside it is the first version of that page, without waveforms; it also tells the story of the diagnosis. Scratch is disposable: the numbers worth keeping are on this page, and the script reproduces the audio. Since 2026-12-05 the script measures through `audio_enhancement.analysis`, so `audio-enhance analyze` on these files gives the same numbers.

## Candidates

- **A Original:** the AAC-decoded mono source.
- **B Current default:** full DeepFilterNet, then `filters.apply_filter_chain` (what `audio-enhance --denoise` produces today).
- **C Experimental all-six:** full DeepFilterNet, then the 2026-10-22 experimental chain with all six stages on, -16 LUFS.
- **D SoundCraft:** full DeepFilterNet, then `soundcraft.py` through `soundcraft-cli` v0.21.0.
- **E Proposed:** the chain in [Options](options.md), option 4.

## Scorecard

| Criterion (pass line) | A | B | C | D | E |
|---|---|---|---|---|---|
| 1 Pause floor (at least 45 dB down) | -44.2 fail | -53.7 | -51.8 | -53.9 | -47.8 |
| 2 Body 80-300 Hz vs original (no more than 3 dB lower) | 0.0 | -0.5 | -0.2 | -0.4 | -0.8 |
| 3a Presence 2-5 kHz vs original (raised) | 0.0 fail | +0.4 fail (unchanged) | +4.5 | -0.4 fail | +4.8 |
| 3b Sibilance 5-8 kHz not raised beyond presence | 0.0 | +0.5 (unchanged) | +1.8 | -7.4 | +1.6 |
| Air 8-12 kHz vs original (information only) | 0.0 | 0.0 | +4.5 | -7.7 | +3.1 |
| 4 Loudness range (8 LU or less) | 4.5 | 3.4 | 3.0 | 4.0 | 3.4 |
| 5a Integrated loudness (-16 plus or minus 0.5) | -10.0 fail | -15.7 (by chance) | -16.2 | -18.5 fail | -16.2 |
| 5b True peak (-1.0 dBTP or lower) | +4.3 fail | +0.4 fail | +0.8 fail | -3.8 | -1.05 |
| 6 Owner prefers it | no | close second | not judged | not judged | **yes** |

B and C are rendered with the fixed high-pass (2026-12-04). Before the fix, both lost 4.4 dB of body and failed criterion 2; B also landed at -16.9 LUFS. E passes every measured criterion. C now fails only on true peak, and B adds no clarity and has no loudness target: it lands at -15.7 LUFS only because peak-normalize happened to put it there. E's pause floor is about 6 dB higher than the full-strength denoisers. That is the deliberate price of capping DeepFilterNet's attenuation at 18 dB, and the pauses are the place to listen for it. Criterion 4 barely discriminates on this file, because the source is already even.

## Problems the measurements exposed

1. **The default high-pass was not an 80 Hz high-pass (fixed 2026-12-04).** `filters.high_pass_filter` builds a 5th-order Chebyshev type II filter with `cheby2(order, 60, cutoff)`. For type II, the frequency argument is the stopband edge, where 60 dB of attenuation is already reached. Measured at 48 kHz: -60 dB at 80 Hz, -36 dB at 100 Hz, -24 dB at 120 Hz, -12 dB at 150 Hz, -2 dB at 200 Hz, flat from about 250 Hz. On the original, this stage alone lowers the 80 to 300 Hz body by 4.0 dB; the full-strength denoiser lowers it by 0.2 dB. B and C both used it. Fixed on the owner's go-ahead: `high_pass_filter` is now a 4th-order Butterworth with its -3 dB point at the stated cutoff (-24 dB at 40 Hz, -0.2 dB at 120 Hz), and `tests/test_high_pass.py` guards that response. The proposed chain uses its own gentler 2nd-order Butterworth at 70 Hz.
2. **Dynamics depend on the recording level.** On this hot file, the default compressor (fixed at -10 dBFS) lowers loudness by 6.5 dB. With the same file gain-staged to -23 LUFS, it lowers it by 2.8 dB. The proposed chain gain-stages first.
3. **Peak-normalize does not prevent inter-sample clipping.** B lands at +0.4 dBTP and C at +0.9 dBTP, although both stay at or under -1 dBFS sample peak. The proposed chain checks true peak with 4x oversampling. In the render script this is a loop that lowers the sample-peak limiter's threshold until the true peak fits, a stand-in for a real oversampled limiter.
4. **SoundCraft's chain is clean but dull** (sibilance -7.4 dB, air -7.7 dB), matching the 2026-10-23 A/B finding, and it has no loudness target.
5. **The denoiser is not the warmth problem.** Full-strength DeepFilterNet changes the tonal balance by under 1 dB in every band, and the gentle setting by even less.

## Did we reach the goal?

Measured: yes for E, on this one recording. Listened: yes. The owner's verdict on 2026-12-05: B and E both sound very good and are hard to tell apart, and E sounds better. So E meets every criterion, including 6.

E also held up on four new takes recorded at different microphone gain settings (2026-12-05, [Gain levels](gain_Levels.md)): it passes every measured criterion on the gain-0 take, and fails only the pause floor where a take has no real pause. E is now the default `voice` chain in real code (2026-12-05), with an oversampled true-peak limiter. On the gain-0 take the real-code output matches the Scratch E in loudness, range, pauses and body; it is 0.8 dB less bright in 4.5-8.5 kHz, because the Scratch limiter changed gain sample by sample and added treble.
