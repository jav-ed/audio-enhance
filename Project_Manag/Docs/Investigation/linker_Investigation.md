# Investigation

Sustained study of whether the enhancement DSP chain in `src/audio_enhancement/filters.py`
is actually good, and what should replace or extend it. Paths to Python code in these
pages (`src/audio_enhancement/...`) point to the Python CLI that the Rust CLI replaced on
2026-12-05; they are in git history. Started 2026-10-22 after measuring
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
- [Rust port](Rust_Port/linker_Rust_Port.md): whether the voice chain should move from Python to Rust (2026-12-05), for speed and for reuse in other projects such as an Android app. Covers sample-level parity with the approved chain, the DPDFNet-8 benchmark (why more cores barely help and the GPU is slower), and why `hushmic-denoiser` runs the model (sherpa-onnx for Android). Start here for "why Rust" or "how fast is it".
- [Noise model](Noise_Model/linker_Noise_Model.md): which AI model removes the noise inside the voice chain: DeepFilterNet 3 (today) against its successor DPDFNet, on our own takes (2026-12-05). Covers pause depth, treble, speed, the paper's 12-language test including Arabic and German, what HushMic reports, and the recommendation to switch once the listening test agrees. Also the Quran recitation test (2026-12-07): the model fades held sounds, so recitations stay unprocessed. Start here for "which noise model and why".
- [Earlier DSP alternatives](Dsp_Alternatives/linker_Dsp_Alternatives.md): the two finished 2026-10-22 comparisons that fed the voice workflow: Spotify's Pedalboard plus pyloudnorm against our chain (rejected after listening), and the six missing stages built as toggleable experimental code (now the default chain's stages).
