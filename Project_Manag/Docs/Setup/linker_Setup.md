# Setup

Setup covers installing and updating the Rust `audio-enhance` CLI (versioned copies, a symlink to the latest, checksummed models, man pages, zsh completion), the video system tools, the recording and Audacity export contract, and the operator commands.

## Docs

- [Install, update and use audio-enhance](local_Setup.md): `Rust/audio_enhance/install.sh` and what it does step by step, where the binary, models, man pages and completion go, updating and rolling back, `--denoise`, `--fast`, `--target-lufs` and the other options with examples, `analyze` and `compare`, the recording and export settings, and the repository checks.
- [Internal repo paths](internal_Repo_Paths.md): first-party shortcuts with host-scoped paths: `artcraft`, which builds and installs `soundcraft-cli`, and the Quran app's `Quran_Code`, `Quran_Assets` and `Quran_Hosting`.
- [SoundCraft install](soundcraft_Install.md): for SoundCraft evaluations by hand (the CLI's `--chain soundcraft` went with the Python CLI): where `soundcraft-cli` comes from (source build by the `artcraft` repository, not the ArtCraft Launcher), how to update it, and what to re-check after an update.
- [External reference repos](repos_List.md): optional source checkouts under `Repos/` (HushMic, DeepFilterNet, CrispVoice, podcast-audio-lab) for upstream inspection; the build takes `hushmic-denoiser` from its git tag, never from these checkouts.
