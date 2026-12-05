# Setup: External Reference Repos

External source and documentation checkouts live under the gitignored `/Repos/` folder. This manifest is the tracked source of truth for optional shallow clones used to inspect upstream implementation details.

- **HushMic**: source of `hushmic-denoiser`, the Rust crate that runs DPDFNet for our chain (pinned to tag `v1.0.0` in `Rust/voice_dsp/Cargo.toml`, which builds from git, not from this clone). Useful for its model URLs and checksums (`packaging/flatpak/`), its engine comparison (`docs/comparison.md`) and the native engine.
  - URL: https://github.com/Fovty/hushmic
  - Clone: `git clone --depth 1 --branch v1.0.0 https://github.com/Fovty/hushmic.git Repos/hushmic`
- **DeepFilterNet**: the noise model before 2026-12-05 (see `Decisions/noise_Model.md`); upstream reference only, nothing in the project uses it any more.
  - URL: https://github.com/Rikorose/DeepFilterNet
  - Clone: `git clone --depth 1 https://github.com/Rikorose/DeepFilterNet.git Repos/DeepFilterNet`
- **soundcraft**: no clone under `Repos/` (removed). The source and the installed
  `soundcraft-cli` both come from the managed clone in the first-party `artcraft` repository;
  see [SoundCraft install](soundcraft_Install.md).
- **CrispVoice**: open-source reference for a working, local voice-enhancement chain
  (clarity pre-clean, generative restoration, mastering EQ/de-ess/compression/loudness).
  Reference only; not imported.
  - URL: https://github.com/Francium-Tech/CrispVoice
  - Clone: `git clone --depth 1 https://github.com/Francium-Tech/CrispVoice.git Repos/CrispVoice`
- **podcast-audio-lab**: open-source reference for diagnosing a recording's real problems
  before picking enhancement models, and for a loudness-matched layer-by-layer comparison
  methodology. Reference only; not imported.
  - URL: https://github.com/priyajnvian/podcast-audio-lab
  - Clone: `git clone --depth 1 https://github.com/priyajnvian/podcast-audio-lab.git Repos/podcast-audio-lab`
