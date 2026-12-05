# Architecture

The production architecture separates operator intent, batch safety, shared DSP, and media-specific I/O. Audio and video commands use different adapters but converge on the same `AudioBuffer` and `EnhancementPipeline` contracts.

## Docs

- [CLI, batch, pipeline, and media flow](audio_Pipeline.md): exact command routing, normalized sample contract, filter sequence, denoising sample-rate round trip, atomic outputs, deletion boundary, and module ownership.
- [Analysis: measuring against the goal](analysis.md): the `audio-enhance analyze` command and the `analysis/` module behind it (loudness, true peak, loudness range, pause floor, tonal balance, pass or fail per goal criterion), why it reads files at their real level instead of the fitted processing level, and how a comparison script reuses it.
- [Comparison: the listening page](comparison.md): the `audio-enhance compare` command that builds a page with one synced player, waveform and loudness over time per version, blind mode, the goal scorecard and a verdict box; the shared listening level, what the output folder holds, why a test server must support range requests, and how a script passes its own version names.
