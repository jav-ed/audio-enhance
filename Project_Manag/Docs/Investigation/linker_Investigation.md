# Investigation

Sustained study of whether the enhancement DSP chain in `src/audio_enhancement/filters.py`
is actually good, and what should replace or extend it. Started 2026-10-22 after measuring
that the hand-rolled compressor and limiter are slow and loudness-inconsistent on real
speech. For what "good" even means here, see the domain definition in
`Project_Manag/Docs/Descr/linker_Descr.md`; this area holds the tool-by-tool work that tests
against it, not the definition itself.

## Docs

- [Voice workflow](Voice_Workflow/linker_Voice_Workflow.md): the conclusion of this
  investigation (2026-12-04): the goal with measurable pass lines, a diagnosis of our own
  recording, the options and the recommended diagnosis-driven chain, and a five-candidate
  scorecard. It also records the bugs it found in the default chain: the "80 Hz" high-pass
  that cut up to ~200 Hz (fixed 2026-12-04), dynamics that depend on recording level, and
  inter-sample clipping after peak-normalize. Start here for "what should we do now".
- [SoundCraft](Soundcraft/linker_Soundcraft.md): evaluating and using `storytold/soundcraft`
  as a secondary, opt-in DSP backend: its built-in processors, a real scripting gotcha, the
  2026-10-22 listening verdict, its wiring into `src/audio_enhancement/soundcraft.py`, and
  the v0.15 to v0.21 release review (2026-12-04).
- [Pedalboard and pyloudnorm DSP comparison](pedalboard_Dsp_Comparison.md): measured timing
  and loudness numbers for the current hand-rolled chain versus Spotify's Pedalboard library
  plus ITU-R BS.1770 loudness normalization, on real speech audio from this repo, and why it
  was rejected after listening. Closed; kept flat rather than as its own subfolder since it is
  one finished topic, not an ongoing one.
- [Experimental Python chain](experimental_Python_Chain.md): the six missing/contested
  stages from the filter overview, implemented as real, independently toggleable, opt-in
  code (`src/audio_enhancement/experimental/`), plus the toggle-based comparison page used
  to decide which ones earn their place.
