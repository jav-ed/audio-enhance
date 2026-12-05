# Research

This area owns lightweight external findings about audio processing, codecs, media containers, or dependency behavior: what others have published, read and summarized for our use. Implementation-specific behavior belongs in Architecture, and sustained tool investigations get their own Investigation area.

## Docs

- [DPDFNet paper](dpdfnet_Paper.md): the 2026 paper (arXiv 2512.16420) that extends DeepFilterNet2 with dual-path RNN blocks, an over-attenuation loss and fine-tuning for long recordings with pauses. Covers its scores against DeepFilterNet 2 and 3, its compute cost, the caveat that it is evaluated at 16 kHz while we record at 48 kHz, and what that means for our noise removal and an Android app.
