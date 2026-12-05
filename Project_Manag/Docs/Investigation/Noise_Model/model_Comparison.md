# Model comparison: DeepFilterNet 3 against DPDFNet

Chain E rendered three times per take, with only the noise model changed and every model capped at 18 dB of attenuation. It covers what we measured, what the paper and HushMic say, and what we recommend. Measured 2026-12-05. The owner chose DPDFNet-8 with a tone match and a pause reducer by listening; the decision is in [Noise model decision](../../Decisions/noise_Model.md).

## What was compared

- **DeepFilterNet 3:** today's model, through PyTorch (`DeepFilterDenoiser(18)`).
- **DPDFNet-2 and DPDFNet-8:** the `dpdfnet` 0.6.0 package (ONNX Runtime), models `dpdfnet2_48khz_hr` and `dpdfnet8_48khz_hr`, with `attn_limit_db=18`.
- **Takes:** the gain test takes Lvl_0, Lvl_3 and lvl_7. The fourth, "pause", is Lvl_0 with 6 s of its own room tone inserted at 12 s. It tests the paper's case of speech returning after a long silence.
- **The same chain around each model:** level to -23 LUFS, denoise, then chain E's post-denoise stages. The outputs line up sample for sample.
- **Scripts and listening files (gitignored):** `Scratch/Model_Compare/` holds `render.py`, `dpdfnet_Run.py`, `options.py` and `dpdf_Tune.py`, one `Compare_<take>/index.html` per take, and the Audacity sets in `Listen_Lvl_0/`.

## Goal metrics

From `audio-enhance analyze` against the raw take. "Pause" is the floor in the speech pauses (goal <= -45 dB). The band columns are the change against the raw take.

| Take | Model | Pause dB | Presence | Sibilance | Air | Goal |
|---|---|---|---|---|---|---|
| Lvl_0 | DeepFilterNet 3 | -47.1 | +3.6 | +1.8 | +2.8 | passes |
| | DPDFNet-2 | -46.9 | +2.4 | -2.0 | -2.8 | passes |
| | DPDFNet-8 | -49.2 | +1.2 | -5.4 | -5.1 | passes |
| Lvl_3 | DeepFilterNet 3 | -35.6 | +3.4 | +0.3 | +3.0 | fails pauses |
| | DPDFNet-2 | -43.7 | +2.8 | -5.8 | -5.2 | fails pauses |
| | DPDFNet-8 | -45.8 | +3.3 | -5.8 | -5.5 | passes |
| lvl_7 | DeepFilterNet 3 | -44.9 | +3.2 | +0.3 | +3.9 | fails pauses |
| | DPDFNet-2 | -50.4 | +1.8 | -1.0 | +1.2 | passes |
| | DPDFNet-8 | -49.5 | +2.1 | -2.0 | +0.5 | passes |
| Pause | DeepFilterNet 3 | -50.0 | +3.4 | +1.4 | +3.5 | passes |
| | DPDFNet-2 | -59.0 | +2.3 | -1.3 | -2.3 | passes |
| | DPDFNet-8 | -59.1 | +0.9 | -5.4 | -4.2 | passes |

Loudness (-16.1 to -16.2 LUFS), true peak (-1.02 dBTP), body (-0.1 to -1.2 dB) and loudness range (1.4 to 4.3 LU) pass for every version.

What it shows:

- **Pauses: DPDFNet wins clearly.** With DPDFNet-8 every take passes the pause goal; with DeepFilterNet 3, two of four fail. After the long pause, both DPDFNet models leave the room 9 dB quieter.
- **Treble: DPDFNet leaves less.** Sibilance and air drop 4 to 8 dB against DeepFilterNet 3, most of all on the hot take Lvl_3 and with DPDFNet-8. Part of it is hiss that DeepFilterNet 3 left in, part may be the voice's own brightness. Chain E's presence and air boosts and its de-esser were tuned on DeepFilterNet 3's output, so a switch may need them retuned after listening.

## Time

Seconds for the noise removal alone, on this laptop:

| Take (length) | DeepFilterNet 3 (PyTorch, all cores) | DPDFNet-2 (ONNX, 1 thread) | DPDFNet-8 (ONNX, 1 thread) |
|---|---|---|---|
| Lvl_0 (31.4 s) | 0.7 | 4.6 | 14.1 |
| Lvl_3 (18.9 s) | 0.4 | 3.7 | 9.1 |
| lvl_7 (41.0 s) | 1.0 | 7.6 | 19.8 |
| Pause (37.2 s) | 1.0 | 7.8 | 19.9 |

The `dpdfnet` package runs one frame at a time from a Python loop on one thread, so these are worst-case numbers. HushMic reports DPDFNet-8 at about 0.1 times real time on one core with the authors' native C engine, and about 0.3 with ONNX Runtime. The hope that a Rust CLI splitting the file across 10 cores would need only 6 to 20 s for 10 minutes did not hold: measured, it takes about 3 minutes, because the 15 W laptop is bound by power and memory bandwidth, and the MX550 GPU is slower still ([Benchmark](../Rust_Port/benchmark.md)). For a file tool that is acceptable, so speed did not decide between the models.

## What the paper says

The full summary is in [DPDFNet paper](../../Research/dpdfnet_Paper.md). For this decision:

- **It beats DeepFilterNet 3 on every benchmark's aggregate.** The biggest gap is on noisy, long recordings (PRISM 0.95 and 1.00 against 0.82).
- **It is trained not to cut speech after long silences.** That is the fine-tuning on 30 to 40 s segments, and it matches our pause take.
- **Languages:** the paper's own stress test uses 12 languages: Arabic, Dutch, French, German, Hungarian, Korean, Polish, Portuguese, Russian, Spanish, Turkish and Vietnamese. DPDFNet beat DeepFilterNet 3 on that set.
  - Its training speech is DNS4's six languages plus English read speech.
  - Arabic was only tested, not trained on.
  - Neither model was built for recitation, with its long vowels and melodic lines. An Arabic recitation take of our own is the missing check.

## What HushMic says

[HushMic](https://github.com/Fovty/hushmic) (MIT or Apache-2.0, Rust) is a Linux microphone noise suppressor built on DPDFNet. Its README ranks DPDFNet first, ahead of DeepFilterNet 3, Krisp and RNNoise: DNSMOS overall 3.20 against 2.97. Its own comparison page states the limits: three constructed clips with one voice, scored by an estimator, not a listening test.

So it supports the choice, but it is the weakest of the three sources. The paper and our own takes carry more weight. What HushMic gives us that matters more is code:

- **`hushmic-denoiser`:** a Rust crate. 48 kHz mono in, cleaned audio out, an attenuation limit, `Send`, on ONNX Runtime through `ort`. An optional `native` feature adds Ceva's C engine, which uses under half the CPU on x86-64.
- **Install:** it is not on crates.io; use the git tag `v1.0.0`. It loads `libonnxruntime.so` at runtime unless ort's downloaded binaries are configured.
- **What it replaced:** our libDF and tract code, including the tract `=0.21.4` pin. The Rust chain now uses it ([Runtimes](../Rust_Port/runtimes.md)).

## The model alone takes part of the voice

Noise removal only, no chain, on Lvl_0, in dB against the original while speaking:

| Band | DeepFilterNet 3 | DPDFNet-8 |
|---|---|---|
| 150-600 Hz | -0.2 | -0.4 |
| 600-1200 Hz | -0.5 | -1.6 |
| 1200-2500 Hz | -0.5 | -2.3 |
| 2500-4500 Hz | -0.4 | -3.2 |
| 4500-8500 Hz | -0.3 | -5.7 |
| 8500-16000 Hz | -0.6 | -6.4 |

DeepFilterNet 3 leaves the voice untouched; DPDFNet-8 dulls it from 600 Hz upward. The owner heard this on Lvl_0 as lost warmth and character, with DPDFNet-8 plus chain E sounding worse than the unprocessed take. A likely cause is the training data: DNS4 downsampled to 16 kHz, which holds nothing above 8 kHz.

## Fixing the voice loss

| Option | Result | Verdict |
|---|---|---|
| Lower attenuation cap (6, 10, 12 dB) | At 12 dB it removes less noise than DeepFilterNet 3 and still cuts the voice up to 5 dB | rejected |
| Quieter or louder model input (-30, -16 LUFS) | Changes the loss by at most 0.4 dB | rejected |
| Fixed correcting EQ (two shelves fitted over all takes) | Right on average, wrong per take: too dull on Lvl_0, too bright on Lvl_3 and lvl_7 | rejected |
| DeepFilterNet 3 while speaking, DPDFNet-8 in pauses | Voice untouched, pauses no better than a pause reducer alone | rejected |
| Voice protection (no bin cut more than 2 dB while speaking) | Voice still loses up to 1.9 dB | rejected |
| **Tone match** (per-recording linear-phase EQ, measured while speaking) | Every band back to within 0.1 dB of the original | **kept** |
| **Pause reducer** (pauses down 10 dB, 75 ms held around every word) | Lvl_0 pause floor from -46.7 to -54.6 dB | **kept** |

Tone match also lifts the leftover hiss in the pauses, so on its own it ends level with DeepFilterNet 3 there. The pause reducer after it supplies the depth.

## Listening verdict

Lvl_0 after the full chain, all at -16 LUFS:

| Version | Pause floor | Presence | Sibilance | Air | Owner's verdict |
|---|---|---|---|---|---|
| DPDFNet-8, chain E | -49.2 | +1.2 | -5.4 | -5.1 | worse than the original |
| **DPDFNet-8, tone match, pause reducer, chain E** | -54.6 | +4.0 | +1.2 | +1.3 | **the winner: much cleaner, better than the original** |
| DeepFilterNet 3, pause reducer, chain E | -54.6 | +3.6 | +1.8 | +2.8 | close second |

A last review of chain E on the winner found the 260 Hz mud cut deepening a natural dip in the voice. The owner preferred the version without it, which is now the final chain (pause floor -55.4 dB, body -0.1, presence +2.7, sibilance -0.4, air +0.2 against the original).

The two front-runners measure nearly alike. The owner heard the DPDFNet version as clearly cleaner, most likely because of the noise under the voice while speaking, which the pause floor does not measure.
