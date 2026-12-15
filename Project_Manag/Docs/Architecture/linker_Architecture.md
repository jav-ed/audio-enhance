# Architecture

`audio-enhance` is a Rust CLI (`Rust/audio_enhance/`) on the `voice_dsp` library (`Rust/voice_dsp/`), which holds the voice chain; it replaced the Python CLI on 2026-12-05. It separates operator intent, batch safety, the shared chain and media-specific input and output: audio and video use different adapters but converge on one mono f32 pipeline.

## Docs

- [CLI, batch, pipeline, and media flow](audio_Pipeline.md): command routing, the mono sample contract, the voice chain's steps (DPDFNet-8 or `--fast` DPDFNet-2, tone match, rumble cut, pause reduction and Natural dynamics), why denoising needs 48 kHz, video remuxing at the source's bit rate, atomic outputs, the deletion boundary, and which Rust module owns what.
- [Analysis: measuring against the goal](analysis.md): the `audio-enhance analyze` command and the `analysis/` module behind it (loudness, true peak, loudness range, pause floor, tonal balance, pass or fail per goal criterion), why it reads files at their real level instead of the fitted processing level, and how a comparison script reuses it.
- [Comparison: the listening page](comparison.md): the `audio-enhance compare` command that builds a page with one synced player, waveform and loudness over time per version, blind mode, the goal scorecard and a verdict box; the shared listening level, what the output folder holds, why a test server must support range requests, and how a script passes its own version names.
