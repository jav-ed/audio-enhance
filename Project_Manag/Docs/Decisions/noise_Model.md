# Decision: the noise model (2026-12-05)

The voice chain moves from DeepFilterNet 3 to DPDFNet-8, with two new stages that keep the voice's own tone and clean the pauses, and chain E loses its mud cut. Decided by the owner's listening test on 2026-12-05. Built in the Rust library `Rust/voice_dsp/` on 2026-12-05 and checked against the approved render ([Parity](../Investigation/Rust_Port/parity.md)); since the same day it is what `audio-enhance --denoise` runs, in the Rust CLI that replaced the Python one. The measurements are in [Model comparison](../Investigation/Noise_Model/model_Comparison.md).

## The chain chosen on 2026-12-05

The settings and measurements below describe the original switch. [Natural](natural.md) superseded the filter order and compressor settings on 2026-12-15.

1. Level to -23 LUFS (as before).
2. **DPDFNet-8** (`dpdfnet8_48khz_hr`, Ceva, Apache-2.0), attenuation capped at 18 dB. It replaces DeepFilterNet 3.
3. **Tone match (new):** a linear-phase EQ, measured on each recording, that gives the voice back what the model took from it while speaking. Third-octave smoothing, at most 8 dB either way.
4. **Pause reducer (new):** lowers the pauses by 10 dB. It follows the voice's level and holds 75 ms around every word, so word endings and breaths stay.
5. Chain E **without its mud cut**: high-pass 70 Hz, compressor, de-esser, presence 3.2 kHz, air 10 kHz, -16 LUFS, -1 dBTP. All values as before.

The reference for this chain is `Scratch/Model_Compare/Listen_Lvl_0/5_Chain_Review/Lvl_0__3_Version4_ChainE_NoMudCut.wav` (gitignored), rendered in Python.

## Why

- **DeepFilterNet 3 is at its end.** Release 0.5.6 of 2023 is still the latest, with no newer model. DPDFNet is its successor (DeepFilterNet2 with dual-path recurrent blocks). It scores higher in its paper, also on 12 non-English languages including Arabic and German, and is trained not to cut speech after long silences.
- **DPDFNet alone was rejected.** It removes more noise but takes 2 to 6 dB from the voice above 600 Hz while speaking. The owner heard that as lost warmth and character, worse than the unprocessed recording. A lower attenuation cap, another input level, a fixed correcting EQ and a time switch between the two models were tried and did not fix it.
- **Tone match fixes it.** Measured per recording, it returns every voice band to within 0.1 dB of the original. That also lets chain E's settings, tuned on an untouched voice, stay as they are.
- **The mud cut hit a valley, not a boom.** It came from the 2026-12-04 recording. On the gain-0 reference take (Lvl_0, microphone pointed at the mouth), the voice peaks at 157 Hz (likely its fundamental) and dips at 250 Hz (-7 dB against 500 Hz). The cut at 260 Hz deepened that dip to -9.3 dB and lowered 250 to 400 Hz, the warmth, by 1.5 to 2.3 dB. Without it, the owner preferred the result (2026-12-05).
- **The owner chose it by ear.** Against DeepFilterNet 3 with the same pause reducer, the measured pause depth and tone are nearly equal (-54.6 dB both). The owner heard the DPDFNet version as clearly cleaner and even better than the original. The likely reason is the noise under the voice while speaking, which the pause measurement does not cover. Listening is the goal's deciding criterion.

## What it costs and what it removes

- **Compute:** DPDFNet-8 needs about 12 times the arithmetic of DeepFilterNet 3. In Rust through `hushmic-denoiser` (ONNX Runtime) it takes about 3 minutes per 10 minutes of audio on the laptop ([Benchmark](../Investigation/Rust_Port/benchmark.md)).
- **What went:** libDF and the tract pin left the Rust crate with the switch; DeepFilterNet 3, PyTorch (670 MB) and the whole Python CLI went when the Rust CLI replaced it, the same day.
- **Phone app:** DPDFNet-2 is the realistic size for a phone app; the same stages apply.
- **Open:** a check of an Arabic recitation take and a German take through the chosen chain.

## The fast option: DPDFNet-2 (`--fast`)

Noise removal is about 97 % of the run time (DPDFNet-8: about 3 minutes per 10 minutes of audio on the laptop). So on the owner's request, `--fast` runs the same chain with DPDFNet-2 48 kHz, the smaller model of the same family: same library, same tone match and pause reducer. DeepFilterNet 3 was not brought back for speed: it failed the pause goal on 2 of 4 takes and would need a second runtime in the build. DPDFNet-4 exists only at 16 kHz and would cut everything above 8 kHz.

On Lvl_0 (31 s), measured with `audio-enhance analyze` against the original:

| | Default (DPDFNet-8) | `--fast` (DPDFNet-2) |
|---|---|---|
| Time | 12.9 s | 5.0 s |
| Pause floor | -55.4 dB | -53.7 dB |
| Body, presence, sibilance, air | -0.1, +2.7, -0.4, +0.3 dB | -0.0, +2.5, -0.5, +1.5 dB |
| Goal criteria 1 to 5 | pass | pass |

On 1 and 10 minutes `--fast` is 3.2 and 2.1 times faster ([Benchmark](../Investigation/Rust_Port/benchmark.md)). The air band keeps 1.2 dB more, which may be hiss that DPDFNet-8 removes. **Listening (owner, 2026-12-05, Lvl_0, loudness-matched at -20 LUFS):** no big difference between the two; any difference needs close attention to hear. So `--fast` is fit for everyday use, while DPDFNet-8 stays the default for the best noise removal.
