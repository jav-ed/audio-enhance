# Setup: SoundCraft Install

Where the `soundcraft-cli` binary comes from, and how to update it. The CLI's `--chain soundcraft` went with the Python CLI on 2026-12-05; this page stays for running SoundCraft by hand in evaluations (`Investigation/Soundcraft/`). This project does not build or vendor SoundCraft.

## Where it lives

- **Owner:** the `artcraft` repository (path in [Internal repo paths](internal_Repo_Paths.md)). It builds all storytold "craft" apps from upstream `main` and installs them into `~/.local`. Its own docs start at `Project_Manag/Docs/doc_Start.md` inside it.
- **Binaries:** `~/.local/bin/soundcraft-cli` (used here) and `~/.local/bin/soundcraft` (desktop app, for manual listening only). Both are real files copied in by the installer, not symlinks.
- **Source:** the managed clone `Repos/soundcraft/` inside `artcraft`. Read it, for example `crates/dsp/src/plugins/` for plugin parameters, but never change it: every update resets it hard. This project's old `Repos/soundcraft` checkout is gone.
- **Not** the ArtCraft Launcher. Its AppImages trail upstream `main`; the reasons are in `artcraft`'s `Project_Manag/Docs/Decisions/source_Over_AppImage.md`.
- **Driving it headlessly:** the `Artcraft` skill, installed in this repository too, has a `SoundCraft/` folder with the one-call `run` workflow, the voice plugins and the traps. It is developed in `artcraft`: a finding about the tool in general goes there and is promoted, never edited into this repository's copy, which the next sync overwrites. This project's own integration and findings stay in `Investigation/Soundcraft/`.

## Updating

From the root of `artcraft`:

```sh
just update soundcraft
soundcraft-cli --version
```

It fetches the latest `main`, builds app and CLI in release mode (several minutes), and installs both into `~/.local`. Close the desktop app first, and never run it in parallel with another craft update. The full rules are in `artcraft`'s `Project_Manag/Docs/Setup/update_Scripts.md`.

After an update, run this project's tests and one real `audio-enhance audio <file> --no-denoise --chain soundcraft`. The backend depends on `mix.insert`, `mix.insert_params`, `file.bounce_mix` and the plugin ids `eq_7band`, `de_esser`, `compressor`, `maximizer`. `soundcraft-cli commands --json` (since v0.17) lists every command with its parameters, so two versions can be diffed.
