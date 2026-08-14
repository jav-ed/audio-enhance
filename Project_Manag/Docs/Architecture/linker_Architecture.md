# Architecture

The production architecture separates operator intent, batch safety, shared DSP, and media-specific I/O. Audio and video commands use different adapters but converge on the same `AudioBuffer` and `EnhancementPipeline` contracts.

## Docs

- [CLI, batch, pipeline, and media flow](audio_Pipeline.md): exact command routing, normalized sample contract, filter sequence, denoising sample-rate round trip, atomic outputs, deletion boundary, and module ownership.
