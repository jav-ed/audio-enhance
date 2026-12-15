# Description: Voice Enhancement

What "enhance the voice" actually breaks down into, grounded in published practice and real
open-source prior art, not assumption. Written because picking filters before knowing what
they are supposed to fix was backwards: this comes first, the filter choices come after. This
is the domain definition the DSP investigation works against; the investigation itself (what
we tried, what we measured, what we shipped) lives under `Investigation/`, not here.

## What the term covers, by convention

Cross-checked general audio-engineering sources and Auphonic's own published algorithm docs.
There is a consistent shape, even though exact numbers vary by source:

1. **Technical cleanup** (fix what is broken): noise reduction, dereverb, rumble/hum removal
   (high-pass below 80 to 100 Hz), sometimes bandwidth restoration when the source microphone
   or codec cut off high frequencies.
2. **Tonal shaping** (make it pleasant): corrective EQ first (common targets: a narrow cut in
   the muddy 200 to 500 Hz range, a narrow cut in the nasal 800 Hz to 1.5 kHz range), then
   creative EQ after compression (wide, gentle boosts for presence and air).
3. **Dynamics control** (even it out): compression to narrow the loudness range, de-essing to
   tame sibilance, a limiter for peak safety.
4. **Loudness normalization** (consistent level across episodes and platforms): a measured
   LUFS target, not a peak target. Targets vary by destination: roughly -14 LUFS for music
   streaming loudness matching, -16 to -20 LUFS is common for podcasts specifically, -23 LUFS
   for EBU R128 broadcast. There is no single universal number; the target depends on where
   the audio is going.
5. **Restraint.** One source warned explicitly that over-applying the same AI-optimized curve
   to everything produces a "clinical" or "corporate" sound. The goal is fixing technical
   flaws, not erasing what the speaker's voice actually sounds like.

Auphonic's own pipeline matches this shape with named stages: an Adaptive Leveler (corrects
speaker-to-speaker loudness, leaves background alone), a denoiser with separate static
(reverb and steady noise) and dynamic (everything but voice and music) modes, and a loudness
normalizer with a true-peak limiter and presets per target standard.

## Real open-source prior art (found via `gh search repos`, not assumed)

Two repos are directly on point, not just adjacent:

### Francium-Tech/CrispVoice (34 stars)

A working, local, open-source alternative to Adobe Podcast Enhance / cleanvoice.ai. Its chain,
read from its own README:

1. **Clarity front-end**: a speech-enhancement transformer (ClearerVoice, MossFormer2)
   pre-cleans the recording before the next stage, because feeding a cleaner input to the
   re-synthesis model measurably improved intelligibility.
2. **Restoration**: Resemble Enhance, a generative model, re-synthesizes the voice at 44.1 kHz,
   adding back bandwidth and body a cheap microphone never captured.
3. **Texture blend**: 25% of a DeepFilterNet-denoised copy (not the raw source) is mixed back
   into the re-synthesized output. Pure re-synthesis alone sounds subtly synthetic; this blend
   restores natural transients, breaths, and room decay. Found by blind A/B testing against a
   commercial reference, and called out as the single change that moved the result from
   "processed" to "studio."
4. **Mastering**: a broadcast-style ffmpeg chain: chest-warmth EQ, articulation and air EQ,
   de-essing, gentle 2:1 compression, EBU R128 loudness normalization to -19 LUFS.

This is evidence, not just a claim, that de-essing plus a shaped EQ plus loudness
normalization (stages 2 to 4 of this document's shape) is a real, shipped, well-regarded
recipe, and that generative restoration (stage 1, bandwidth recovery) is a distinct, separate
problem from denoising, with its own specific failure mode (sounding synthetic) and a specific
documented fix (blend back some of the non-generative signal).

### priyajnvian/podcast-audio-lab

An explicitly unfinished "lab," not a tool, trying to beat Adobe Podcast Enhance on Zoom
recordings with open models (Resemble Enhance, ClearerVoice, LavaSR, VoiceFixer, WPE, FFmpeg).
Its value here is methodology, not its specific chain:

- **Diagnose before picking filters.** Its first real finding was that Zoom recordings have
  almost no noise; the actual problems were dull tone, a codec cutoff, and room echo. That
  changed which models were worth trying at all. We have not done this diagnostic step on our
  own new-mic recording yet; see the open item below.
- **Loudness-match everything before listening**, every time, because louder always sounds
  better and will fool you. This matches what the DSP investigation already does (see
  `Investigation/Dsp_Alternatives/pedalboard_Dsp_Comparison.md`'s safe-shared-target fix).
- **Render each layer of the chain separately** so you can hear which stages actually earn
  their place. Their own finding: two of their seven filter stages barely did anything.
- **An objective naturalness score (UTMOS) can fail to discriminate** between real options; it
  did on their real Zoom audio. Trust ears over the score when they disagree.
- Honest about limits: no full-episode test yet, generative restoration is slow on CPU
  (roughly realtime-to-several-times-realtime depending on model and hardware), and multi-
  speaker tracks need separate handling.

## Deeper findings after cloning both repos (2026-10-22)

Cloned at `Repos/CrispVoice` and `Repos/podcast-audio-lab` (see `repos_List.md`). Their
`ARCHITECTURE.md` and `FINDINGS.md` go well past the READMEs:

**CrispVoice's exact mastering EQ**, fitted by ear against a commercial reference: bass shelf
+3.5 dB at 160 Hz (chest warmth), +1.5 dB at 400 Hz with -1.5 dB at 280 Hz (a narrow
body/articulation scoop), +2.5 dB at 9 kHz and +1 dB at 10 kHz (air), then de-esser, a gentle
2:1 compressor at -22 dB threshold, a limiter, and loudnorm to -19 LUFS EBU R128. Four hard
lessons from their own tuning:

1. **Peak clipping was their biggest bug**, not a theoretical risk. Their generative model
   emits peaks above digital full scale, and encoding without normalization hard-clips them
   into audible crackle; spectral averages never showed it, only waveform peaks did. This is
   the same failure mode the DSP investigation already hit twice on real audio (see
   `Investigation/Dsp_Alternatives/pedalboard_Dsp_Comparison.md`'s clipping catch and the raw +0.21 dBFS source
   clip), from an unrelated project. It is a recurring trap, not a one-off.
2. **A numerically accurate EQ match sounded worse.** A 28-band FIR filter matched to the
   reference within +-1 dB sounded "phasey and smeared" from FIR ringing. Gentle low-order
   filters beat a surgical curve, even when the curve measures better.
3. Re-synthesis alone sounds synthetic; blending **75% synthesis with 25% of a
   phase-preserving denoise of the cleaned original** (not the raw original) restored natural
   transients, breaths, and room decay.
4. Aggressive denoising sounded "watery": a gentler setting beat a stronger one, and noise
   gates and multiband compressors introduced more artifacts than they removed.

**podcast-audio-lab's diagnosis of its own Zoom recordings**, as a worked example of
"diagnose before picking filters": noise was not the problem (Zoom's own gating already
handles it); the real problems were a dull/boxy tone (250 to 500 Hz was the loudest band, with
4 to 7 kHz about 17 dB lower), a hard codec cutoff near 12 kHz, and, on a different recording,
room echo. They also independently hit the exact finding this project hit on file 6 this
session: their "stereo" track was fake, left and right identical. And a finding worth sitting
with: **on their material, the rumble cut (high-pass) and the de-esser did almost nothing.**
The mud cut (250 Hz) was the single biggest audible change, and the compressor came second.
This does not mean de-essing is useless here (our material and microphone are different, and
it already measured as sounding good in the 2026-10-22 listening test), but it is a concrete
warning against assuming a stage matters just because a respected chain includes it: their own
`render_layers.sh` renders each stage separately, loudness-matched, specifically to catch this,
and we have not done the equivalent on our own chain yet.

They also found that an objective naturalness score (UTMOS) could not discriminate between any
of their options on real, compressed Zoom audio: the source material set a ceiling the metric
could not see past, so the final calls were made by ear, with the numbers used to explain what
the ears heard, not to decide. That matches what just happened in this project: Pedalboard's
textbook-correct design lost to listening, not to a measurement.

And, separate from any of the software: their biggest likely win was recording each speaker on
a separate track, and a less echoey room. Worth remembering before assuming more DSP is the
answer to a mediocre source recording.

## Filter overview at the time of the Python investigation

The table below predates the Rust port. For the shipped stages and current settings see the [audio pipeline](../Architecture/audio_Pipeline.md) and [Natural decision](../Decisions/natural.md).

| Stage | Status here | Notes |
|---|---|---|
| Noise reduction | Have (DeepFilterNet3) | Confirmed current/best packaged version; see `Investigation/Soundcraft/evaluation.md`. The default voice chain caps its attenuation at 18 dB (2026-12-05). |
| Rumble / high-pass | Have (Python, fixed 2026-12-04), have (SoundCraft) | The Python "80 Hz" filter used to cut up to ~200 Hz and cost 4 dB of body; now a true 80 Hz Butterworth (see `Investigation/Voice_Workflow/results.md`). podcast-audio-lab found a real rumble cut nearly inert on Zoom audio. |
| Corrective/mud-cut EQ | Default (2026-12-05) | `stages/eq.py`'s `mud_cut_eq`, 260 Hz -3 dB in `voice_chain.py`. |
| Presence/air EQ | Default (2026-12-05) | `stages/eq.py`'s `presence_eq`/`air_shelf_eq`, +2.5 dB at 3.2 kHz and +2 dB from 10 kHz in `voice_chain.py`. |
| De-essing | Default (2026-12-05); have in SoundCraft (validated good 2026-10-22) | `stages/de_esser.py`, split-band dynamics reusing `filters.compress_audio`. |
| Compression | Default gentle 2.5:1 at -24 dB on a -23 LUFS working level (2026-12-05); classic 4:1 under `--chain classic`; have in SoundCraft (validated good) | See `voice_chain.py` and `Investigation/Dsp_Alternatives/pedalboard_Dsp_Comparison.md`. |
| Limiting | Default true-peak limiter to -1 dBTP (2026-12-05, `stages/true_peak.py`); sample-peak limiter in the classic chain; have in SoundCraft (as "maximizer") | The true-peak one detects on the 4x oversampled signal, where the sample-peak one let overs through. |
| Loudness normalization (LUFS) | Default (2026-12-05) | `stages/loudness.py` via `pyloudnorm`, -16 LUFS unless `--target-lufs` says otherwise; the classic chain still peak-normalizes. |
| Dereverb | Missing everywhere | Not attempted. podcast-audio-lab rated every dereverb tool it tried as "mediocre" except Resemble Enhance used as a strong denoiser first. |
| Generative bandwidth restoration | Missing everywhere | What CrispVoice's Resemble Enhance stage does. Slow on CPU (minutes per minute of audio per podcast-audio-lab's own measurements) and has its own specific failure mode (sounding synthetic) with a specific fix (blend back original). A bigger, separate decision, not a quick add. |
| Diagnosis of what is actually wrong with our recording | Done 2026-12-04 | Too hot, boomy, dark, mild hiss, full bandwidth; see `Investigation/Voice_Workflow/diagnosis.md`. |

## What this means for this project, not yet decided

Stages we already have: noise reduction (DeepFilterNet), rumble removal (high-pass),
compression, limiting. Stages confirmed missing from the Python pipeline, present in
SoundCraft, and validated as sounding good in the 2026-10-22 listening test: de-essing,
7-band EQ. Stages missing everywhere in this project: loudness normalization to a measured
LUFS target (confirmed necessary; see the Pedalboard comparison doc), dereverb, bandwidth
restoration / generative re-synthesis.

Done on 2026-12-04 (see `Investigation/Voice_Workflow/diagnosis.md`); kept here as the reasoning. The honest next step before choosing filters was: **diagnose what is actually
wrong with our own new-mic recording**, the way podcast-audio-lab diagnosed Zoom's real
problem before picking models, rather than assuming which stages matter most. Is there audible
reverb? A bandwidth ceiling from the mic or its preamp? Background noise beyond what
DeepFilterNet already removes? That answer should drive which of the missing stages above are
worth adding, in what order, more than this document's general survey does.
