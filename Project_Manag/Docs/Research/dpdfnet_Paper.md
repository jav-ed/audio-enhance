# DPDFNet paper: a successor to DeepFilterNet

What the DPDFNet paper claims, and what it means for our noise removal (DeepFilterNet 3 inside chain E). Read 2026-12-05. Our own test on our recordings is in [Model comparison](../Investigation/Noise_Model/model_Comparison.md).

**Paper:** Rika, Sapir, Gus (Ceva Technologies), *DPDFNet: Boosting DeepFilterNet2 via Dual-Path RNN*, [arXiv:2512.16420](https://arxiv.org/abs/2512.16420) (v3, 2026-06-16, [PDF](https://arxiv.org/pdf/2512.16420)). The code is in the [repository](https://github.com/ceva-ip/DPDFNet), the models are on [Hugging Face](https://huggingface.co/Ceva-IP/DPDFNet), and both are Apache-2.0.

## What they changed

- **Architecture:** DeepFilterNet2 with dual-path RNN blocks added to both encoder branches. One recurrent pass runs across frequency within each frame, the other across time per frequency. This gives the model longer context in time and across bands. The suffix counts the blocks: DPDFNet-2, -4, -8.
- **Over-attenuation loss:** an extra training penalty when the model removes speech energy along with the noise. They report it trades a little more residual noise for clearly better speech preservation.
- **Fine-tuning for long recordings:** after normal training on 3 s clips, the model was trained further on 30 to 40 s segments. Without it, the model cut off the start of speech after 3 to 4 s of silence and let noise leak through after long pauses. That case matters for us: our takes have pauses.
- **Languages:** their stress test uses clean speech in 12 languages from Speech-MASSIVE: Arabic, Dutch, French, German, Hungarian, Korean, Polish, Portuguese, Russian, Spanish, Turkish and Vietnamese, in clips of about 2.5 minutes with silences of up to 15 s. Training speech is DNS4's six languages plus English read speech, so Arabic is tested but not trained on.
- **Training data:** DNS4 downsampled to 16 kHz, plus English LibriSpeech (MLS), MUSAN and FSD50K noise, and room reverberation.

## Their results

PRISM is their own aggregate score (0 to 1, normalized among the models compared), so it stretches small gaps. The single metrics are shown next to it.

| Test set | DeepFilterNet 3 | DeepFilterNet 2 | DPDFNet-2 | DPDFNet-8 |
|---|---|---|---|---|
| Their multilingual low-SNR set, PRISM | 0.82 | 0.75 | 0.95 | 1.00 |
| Same set, PESQ | 2.82 | 2.59 | 3.14 | 3.20 |
| VoiceBank+DEMAND, PRISM | 0.84 | 0.85 | 0.90 | 0.93 |
| DNS4 blind, PRISM | 0.90 | 0.93 | 0.96 | 0.98 |
| DNS4 blind, DNSMOS overall | 2.96 | 3.02 | 3.11 | 3.12 |
| Compute (GMACs per second, 16 kHz) | 0.35 | 0.36 | 1.35 | 4.37 |

## What it means for us

- **Better on paper, especially in noisy, multilingual audio.** On the cleaner benchmarks the gain over DeepFilterNet 3 is smaller, and on some single metrics DeepFilterNet 2 or 3 still win (for example NISQA MOS on DNS4).
- **The paper evaluates at 16 kHz.** Our recordings are 48 kHz. The repository's `_48khz_hr` models are the ones we would use, and the paper does not score them. Only our own listening can.
- **It costs more compute:** DPDFNet-2 needs about 4 times the arithmetic of DeepFilterNet 3, DPDFNet-8 about 12 times. On their edge chip, DPDFNet-4 is just real-time and DPDFNet-8 is not. For a phone app, DPDFNet-2 is the realistic size.
- **Packaging is ready.** It comes with ONNX and TFLite files, a PyPI package on ONNX Runtime, a streaming API, and community Rust and Android integrations, listed in [Runtimes](../Investigation/Rust_Port/runtimes.md).
