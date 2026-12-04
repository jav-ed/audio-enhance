# Investigation: Experimental Python Chain

Implemented the six stages `voice_Enhancement_Definition.md`'s filter-overview table
marked missing or contested, as real, independently toggleable code, not a prototype.
Each stage defaults off; `ExperimentalOptions()` with every flag `False` reproduces
`filters.apply_filter_chain`'s output exactly (verified bit-for-bit in
`tests/test_experimental_chain.py`, on both synthetic and real new-mic audio), so this
stays a secondary chain, not a replacement, per the standing constraint in
`Project_Manag/Live_Working/open_Issues.md`. Generative restoration/dereverb is
explicitly out of scope for this pass (needs an AI model; skipped for now, per you
directly).

## What was built

`src/audio_enhancement/experimental/`: `eq.py` (RBJ-cookbook mud-cut/presence bell
filters and an air high-shelf), `de_esser.py` (band-split dynamics, 4-7.5 kHz,
reusing `filters.compress_audio` rather than reimplementing a compressor),
`loudness.py` (LUFS normalization via `pyloudnorm`), and `chain.py`
(`ExperimentalOptions`, `apply_experimental_chain`, `make_experimental_chain`, the
`FilterChain`-compatible factory). All default parameters are tuned for a male
voice (lower presence/de-esser bands than the ranges typical for higher voices); see
the per-filter suggestions this was built from, earlier in this investigation.

## Chain order and the loudness-normalize safety caveat

```
HPF(80Hz) → mud_cut_eq? → compressor(gentle or default) → de_esser? → presence_eq?
→ air_shelf_eq? → limiter(-1dB) → [loudness_normalize? : LUFS gain → limiter(-1dB)
                                                          again : peak-normalize(-1dB)]
```

Peak-normalize can never exceed its target by construction (it rescales to exactly
hit the target peak); a LUFS gain change has no such guarantee, so the limiter runs a
second time after the loudness gain, not just before it, mirroring Auphonic's own
documented shape ("loudness normalizer with a true-peak limiter"). Confirmed on real
audio: the default chain measured -18.43 LUFS; `loudness_normalize` to -16 LUFS
landed at -16.05 LUFS, to -23 LUFS at -23.00 LUFS, both safely under the -1 dBFS
ceiling.

## Validation

Each module has its own tests verifying real signal behavior (measured gain at a
target frequency for the EQ stages, measured ducking for the de-esser, measured LUFS
for loudness normalization, hard-errors on silence/too-short audio), plus a
regression test that the all-off chain matches `apply_filter_chain` exactly and that
every flag individually changes the output. Full suite and `pyright` both clean after
every module, not just at the end. A direct real-audio smoke test on the new-mic
recording (several option combinations, not just synthetic tones) confirmed no
crashes, correct dtype/shape, and peaks within the safety ceiling before the
comparison page was built.

## Not wired into the CLI

`ExperimentalOptions`/`apply_experimental_chain` are real, importable, tested code,
but no new flags were added to `cli.py`/`config.py`/`batch.py` in this pass. The
investigation hasn't concluded; the toggle comparison page below is how this gets
exercised for now.

## Toggle comparison page

`Scratch/Audio_Comparison/create_Toggle_Comparison.py` renders Original, Current
pipeline, and all 64 combinations of the six flags (loudness target fixed at -16
LUFS for this pass), loudness-matched to one shared safe target using the same
method already proven in `pedalboard_Dsp_Comparison.md`. The page
(`toggle_Comparison_Template.html`) has real checkboxes whose combined state picks
one of the 64 pre-rendered files; nothing is live-processed in the browser, since
porting the chain to WebAudio/JS would mean reimplementing all of it a second time.
Output is disposable, gitignored, local-only (not published as a Claude Artifact:
it is your own voice recording, and 66 WAV files are far past Artifact size limits
anyway).
