# linker_Noise_Model

Which AI model removes the noise inside the voice chain. Chain E was built and approved with DeepFilterNet 3 (PyTorch, release 0.5.6 of 2023, no newer model since). On 2026-12-05 we tested its successor DPDFNet by Ceva, which the HushMic project already uses, on our own takes.

Findings:
- DPDFNet removes more noise, but on its own it takes 2 to 6 dB from the voice above 600 Hz. The owner heard that as lost warmth.
- A per-recording tone match gives the voice back fully. With a pause reducer after it, the owner chose DPDFNet-8 by ear over DeepFilterNet 3 with the same pause reducer.
- DPDFNet was tested on 12 languages, among them Arabic and German.
- It costs about 12 times the compute: in Rust about 3 minutes per 10 minutes of audio on the laptop, which is acceptable for a file tool ([Benchmark](../Rust_Port/benchmark.md)).
- A review of chain E on the winner dropped its 260 Hz mud cut, which cut warmth from the reference take.

The decision and its reasons are in [Noise model decision](../../Decisions/noise_Model.md).

## Docs

- [Model comparison](model_Comparison.md): DeepFilterNet 3, DPDFNet-2 and DPDFNet-8 inside chain E on four takes. Covers the goal metrics per take, the time each model took, the voice loss measured with the model alone, the options tried to fix it (cap, input level, fixed EQ, time switch, voice protection, tone match, pause reducer), what the paper and HushMic report (including languages) and the listening verdict. Read it for "which model and why".
- [Quran recitation test](recitation_Test.md): three old recitations (Minshawi, Abdulbasit, Husary) through the model alone, tone match, the full chain and `--fast` (2026-12-07). DPDFNet fades every held sound (madd, ghunnah) while the reciter still holds it, so the chain is not for recitation. Covers the numbers, why a speech model does this, the pause-reducer NaN found on the way, and gentler options if recitations should still be cleaned.
- The paper's own claims are in [DPDFNet paper](../../Research/dpdfnet_Paper.md).
