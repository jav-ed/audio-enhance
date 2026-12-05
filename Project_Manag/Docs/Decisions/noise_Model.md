# Decision: the noise model (2026-12-05)

The voice chain moves from DeepFilterNet 3 to DPDFNet-8, with two new stages that keep the voice's own tone and clean the pauses, and chain E loses its mud cut. Decided by the owner's listening test on 2026-12-05. Not built yet: the code still runs DeepFilterNet 3 until the Rust chain carries the new stages. The measurements are in [Model comparison](../Investigation/Noise_Model/model_Comparison.md).

## The chain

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

- **Compute:** DPDFNet-8 needs about 12 times the arithmetic of DeepFilterNet 3. It is planned for the Rust chain through `hushmic-denoiser` (ONNX Runtime) on all cores.
- **What goes:** once the Rust chain is in place, it removes DeepFilterNet 3, PyTorch (670 MB), libDF and the tract pin.
- **Phone app:** DPDFNet-2 is the realistic size for a phone app; the same stages apply.
- **Open:** a check of an Arabic recitation take and a German take through the chosen chain.
