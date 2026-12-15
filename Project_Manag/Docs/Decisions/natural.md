# Decision: Natural for spoken voice (2026-12-15)

The owner chose Natural over the previous default by listening. It is the one voice chain in audio-enhance 0.2.1, including the browser. The [pipeline](../Architecture/audio_Pipeline.md) lists the settings. The [noise model decision](noise_Model.md) still governs noise removal and tone matching.

## What changed

- Move the existing 70 Hz high-pass just after tone matching. Low rumble could keep the pause detector open even though the next filter removed it. Filter once, before the overlapping pause windows. The browser keeps the filter state through the aligned tone blocks and their final tail.
- Raise the compressor threshold from -24 to -22 dB and lower the ratio from 2.5 to 2. The knee stays at 10 dB. The attack and release settings still limit gain changes to 1 dB per 12 and 120 ms respectively.
- Keep the same de-esser, presence boost, air shelf, pause thresholds and loudness targets. With noise removal off, keep the high-pass and new compressor and skip pause reduction. The faster noise model uses the same processing after inference.

## What we heard and measured

The owner heard the new voice as clearly better and louder in a comparison of the gain 0 take. Both previews measured -23 LUFS integrated. The comparison used the automatic output, with no edits to taps or breaths. No extra output gain was requested.

The 31.38 s take through `--denoise` measured -16.26 LUFS before and -16.18 LUFS after. Its loudness range rose from 2.50 to 2.94 LU. Both peaks measured -1.02 dBTP. The five speech takes passed the measured goals before and after the change. They feature one speaker.

These are pause levels in dB relative to the median, measured with `audio-enhance analyze` on full takes. Lower values mean quieter pauses. The traffic and fan mixes reuse the gain 0 take.

| Input | Previous | Earlier high-pass alone | Natural |
| --- | ---: | ---: | ---: |
| Gain 0 | -55.35 | -55.42 | -55.94 |
| 2024 take | -48.81 | -49.16 | -50.11 |
| Traffic +5 dB | -36.66 | -42.14 | -43.45 |
| Traffic 0 dB | -29.94 | -35.06 | -36.33 |
| Traffic -5 dB | -24.30 | -30.05 | -30.54 |
| Fan 0 dB | -11.15 | -11.15 | -11.63 |

The earlier filter helped with rumble. The fan changed little and all four noisy examples still missed the -45 dB goal. The pause score cannot measure noise under speech. Raising both pause thresholds by 8 dB also reduced some soft word edges, so they stay at -50 and -40 dBFS. Clear and Soft remain listening experiments.
