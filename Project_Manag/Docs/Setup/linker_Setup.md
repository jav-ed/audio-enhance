# Setup

Setup covers the uv-managed Python environment, locked CPU-only dependencies, optional DeepFilterNet support, video system tools, Audacity WAV export contract, and exact operator commands.

## Docs

- [uv installation, dependency sync, and CLI usage](local_Setup.md): Python 3.12 setup, core versus denoise sync, system command checks, supported WAV format, non-destructive examples including `audio-enhance analyze` and `audio-enhance compare`, and verification commands.
- [Internal repo paths](internal_Repo_Paths.md): first-party shortcuts with host-scoped paths: `artcraft`, which builds and installs `soundcraft-cli`.
- [SoundCraft install](soundcraft_Install.md): where `soundcraft-cli` for `--chain soundcraft` comes from (source build by the `artcraft` repository, not the ArtCraft Launcher), how to update it, and what to re-check after an update.
- [External reference repos](repos_List.md): optional source checkouts under `Repos/` (DeepFilterNet, CrispVoice, podcast-audio-lab) for upstream inspection; runtime denoising comes from the locked package.
