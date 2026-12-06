# Quran Recitation Test

Whether `audio-enhance` can clean old Quran recitations for the Quran app (2026-12-07). It cannot: DPDFNet fades every held sound (madd, ghunnah) while the reciter still holds it, and those sounds are central to recitation. The voice chain stays a tool for speech; recitations get no processing from it.

## Material

Surah 93 (Ad-Duha) from MP3Quran's CDN, one old recording per reciter, decoded to 48 kHz float WAV (the CLI takes WAV and video, not MP3):

| Reciter | MP3Quran set | Source format | Length |
|---|---|---|---|
| Minshawi | `muhammad-minshawi/r1` | 44.1 kHz stereo, 128 kbps | 70 s |
| Abdulbasit | `abdulbasit-abdulsamad/r3` | 11,025 Hz stereo, 32 kbps (nothing above 5.5 kHz) | 64 s |
| Husary | `mahmoud-husary/r1` | 44.1 kHz stereo, 130 kbps | 94 s |

The audio stayed local in `Scratch/` (private test only; publishing changed recitations needs the reciter's permission, see Quran_Assets).

## Versions

Five per reciter, compared at matched loudness with `audio-enhance compare`:

1. original
2. denoise only: DPDFNet-8 alone (only a gain to -23 LUFS before it)
3. restore only: plus tone match
4. full chain: `--denoise`
5. full chain with `--fast` (DPDFNet-2)

Versions 2 and 3 came from a scratch example on `voice_dsp`, not from the CLI.

## Result

Every recording enters the model at -23 LUFS. Out of the model alone:

| Reciter | Loudness after DPDFNet-8 | Lost | Pause floor, original to model alone |
|---|---|---|---|
| Minshawi | -36.1 LUFS | 13 dB | -20.3 to -22.6 dB |
| Abdulbasit | -28.6 LUFS | 5.6 dB | -32.3 to -41.7 dB |
| Husary | -23.6 LUFS | 0.6 dB | -37.5 to -53.9 dB |

On a speaking voice the model takes almost nothing from the loudness; on Minshawi it removed 13 dB of the recitation itself while hardly lowering the noise between phrases. DPDFNet-8 and DPDFNet-2 also disagreed strongly on Minshawi (pause -27.6 against -37.5 dB, loudness range 4.6 against 9.0 LU in the full chain), which they did not on the owner's takes.

The owner listened (2026-12-07): terrible, already in the denoise-only version. In the waveform a held sound keeps its level in the original; after the model only its start survives, then it fades while the reciter still holds it.

## Why

A noise model separates voice from noise by change over time: speech changes constantly, noise (fan, hum, hiss) is steady. A sound held for a second or more looks steady, so the model treats it as noise and lowers it further the longer it lasts. Talking never holds one vowel that long, so speech does not suffer; recitation (and singing) does. This is what the model learned, not a setting.

The rest of the chain is tuned for a speaking voice and would hurt recitation even with a better model: the compressor flattens the dynamics, the pause reducer lowers the reverb tail between phrases, and the presence and air boosts lifted Abdulbasit's empty treble by about 21 dB into hiss and codec artefacts.

## Side finding: pause reducer NaN

Abdulbasit's recording holds digital silence. The pause reducer's running power sum (`voice_dsp/src/filters/moving.rs`) drifted to about -7e-17 there, its log was NaN, and the chain stopped with an error. Fixed in `restore/pause_reducer.rs` by clamping the mean at zero, with a regression test. Output only changes where the sum went negative, which takes a window at about -160 dB (digital silence); Minshawi's full-chain output stayed byte-identical.

## What followed in the Quran app

The owner's direction (2026-12-07): recitations get no processing, only a fixed volume per voice that the player applies, never per ayah. Faults in the sound, such as an A'udhu Billah or Bismillah recorded apart and joined in front of a surah, are found and handled in Quran_Code (`Project_Manag/Docs/Investigation/Recitation_Audio_Issues/linker_Recitation_Audio_Issues.md`).

## If old recitations should still be cleaned

A separate research track, each candidate checked by ear on madd and ghunnah:

- removing only a measured hiss profile, taken from a pause in the same recording (spectral subtraction; it does not judge what is voice)
- notch filters for mains hum
- a model trained on singing or music rather than speech
