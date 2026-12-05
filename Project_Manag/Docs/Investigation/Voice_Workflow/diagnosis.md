# Voice Workflow: Diagnosis of the New-Mic Recording

What is actually wrong with our own recording, measured on 2026-12-04 before any filter was chosen. This is the step both prior-art projects did first, and this project had skipped (see `Project_Manag/Docs/Descr/voice_Enhancement_Definition.md`). The source is the new-mic test `5_Amplification_Check.mp4`: AAC stereo at 48 kHz, decoded to mono float, 97.6 s, at `Scratch/new_mic/5_Amplification_Check.wav`.

## Measurements

| What | Value | Meaning |
|---|---|---|
| Integrated loudness | -10.0 LUFS | Very hot for raw speech; typical raw recordings sit around -20 to -25. |
| Peak after decoding | +3.2 dBFS sample, +4.3 dBTP true peak | Peaks above full scale in 60 of 97 seconds. The float decode keeps them, so this file is not hard-clipped. Whether the microphone path clipped before AAC encoding cannot be proven from the file: AAC smears flat tops. |
| Speech to pause | about 49 dB (400 ms RMS, 95th vs 5th percentile) | The room is reasonably quiet. Noise is not the main problem. |
| Loudest band | 160 to 300 Hz | Boomy, close-microphone (proximity) tone. |
| Presence (2.5 to 5 kHz) | about 27 dB below 160 to 300 Hz | Dark: consonants are buried under the low-mids. |
| Noise relative to speech, per band | 57 to 62 dB below in 80 to 600 Hz, only 39 to 43 dB below from 2.5 kHz up | The noise floor is hiss: it sits where the voice is weakest, in the highs. A presence or air boost lifts it too, so denoise must come before the boost. |
| Bandwidth | full, to about 19.5 kHz | No codec or microphone ceiling. Generative bandwidth restoration (CrispVoice's Resemble Enhance stage) is not needed. |
| Channels | one real channel | The original stereo track is dual mono, as found on 2026-10-22. |

## What this means for the chain

1. **Gain staging comes first.** The current chain's compressor and de-esser use absolute thresholds (-10 dBFS and -30 dBFS). On this hot file they work hard; on a quiet recording they would barely act. Normalizing to a fixed working loudness before any dynamics makes the same settings behave the same on every recording.
2. **Tone is the biggest problem, not noise:** too much 160 to 300 Hz, too little 2 to 5 kHz. A moderate mud cut plus a presence lift should matter more than any denoiser setting. This matches podcast-audio-lab's finding that the mud cut was its single biggest audible change.
3. **Warmth is already there.** Lift nothing in the lows; just avoid cutting too much. A high-pass at 70 Hz instead of 80 Hz keeps the chest.
4. **Denoise gently.** The noise is mild hiss, so a capped DeepFilterNet attenuation is enough. Full-strength denoising risks the "watery" sound CrispVoice warned about.
5. **Recording advice, separate from DSP:** lower the input gain by roughly 6 to 10 dB. This file leaves no headroom, and the cheapest fix for possible pre-encoder clipping is at the microphone.

**Correction (2026-12-05):** about 3 dB of the "hot" reading came from our own decode. The file was extracted from the camera video with ffmpeg `-ac 1`, which adds two equal channels at -3 dB each; the real channels peak at full scale, held there by the camera's limiter, not above it. A gain test then showed the knob barely changes the level, so the advice above is replaced by: record at gain 0, pointed at the mouth. See [Microphone gain test](gain_Levels.md).
