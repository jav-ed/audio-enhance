---
name: artcraft
description: Drives storytold's "craft" family of headless-scriptable Rust creative tools (EffectCraft, VectorCraft, PhotoCraft, SoundCraft, FilmCraft) through their CLIs, and keeps them updated from source. Use when building, scripting or rendering with one of these tools, or when a project needs one installed or refreshed to its latest version.
---

# Artcraft

storytold's family of Rust desktop creative apps, each shipping a GUI and a separate `<name>-cli`: EffectCraft (motion graphics and compositing), VectorCraft (vector graphics), PhotoCraft (photo editing), SoundCraft (audio workstation), FilmCraft (video encoding). Drive them headlessly through the CLI, never the GUI. This page covers what all five share: installing, updating and discovering commands. Each tool's own knowledge lives in its folder, linked at the end. The repos release roughly daily, so update before trusting old behavior or assuming an old bug is still there.

## Installing and updating

The binaries `<name>` and `<name>-cli` are real files in `~/.local/bin`, already on `PATH`. A consumer project finds them with `PATH` lookup and never hardcodes a path or links into a source checkout: an update resets that checkout hard.

On `javPc`, all five are built from upstream `main` and installed by the Artcraft repository at `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/02_Online_Presence/05_Content/04_Artcraft`. Use the `remote-helper` skill to confirm the host. From that repository's root:

```sh
just update soundcraft     # or effectcraft, vectorcraft, photocraft, filmcraft
<name>-cli --version       # confirm the new build
```

- **Never run two updates at the same time.** Four at once drove the load average to 29 on a 12-core machine and used up swap, and none finished faster for it.
- Close the app first, and leave the managed clone under that repository's `Repos/<name>/` clean: the update refuses to run on local changes or local commits. A manual `git fetch` inside a clone moves `origin/main` and blocks the next update; that repository's `Project_Manag/Docs/Setup/update_Scripts.md` says how to clear it.
- An update takes several minutes (a full Rust release build). Installing through the ArtCraft Launcher's AppImages is not used: they trail `main`.

## Discovering what a tool can do

Ask the installed CLI, not the clone's docs, which drift from what is installed:

- `<name>-cli --help` for the top-level commands.
- `<name>-cli commands` for the engine-command registry, the same ids scripts use. The tool pages give each tool's richer variants (filters, JSON output, effect or plugin catalogs).

When a CLI cannot tell you something, read the source in the managed clone (`Repos/<name>/` of the Artcraft repository). Read it only: never edit it.

## Tools

- [EffectCraft](EffectCraft/effectcraft.md): headless scripting with the After-Effects-style object model, rendering a comp, applying built-in effects and setting their parameters, and the effect catalog. Its folder also holds the gotchas (a Null layer's anchor point, WebM alpha hidden by ffmpeg's default decoder, CC Particle World ending early).
- [SoundCraft](SoundCraft/soundcraft.md): processing a file in one headless call (`run --cmd ... --bounce`) and the other CLI commands. Its folder also holds the built-in plugins for voice work with where their parameters are defined, and the traps and limits (numeric toggles, dual-mono bounce, sample-peak maximizer, no LUFS target, no denoiser).
- VectorCraft, PhotoCraft and FilmCraft: installed the same way, not yet driven by an agent. Start from `<name>-cli --help` and do not assume they match EffectCraft one for one.

## Growing this skill

Each tool has its own folder named after it (`SoundCraft/`), with an entry page named after the tool (`soundcraft.md`) that covers its common case and links to its topic pages. A tool gets its folder with its first proven finding, not before. When an entry page starts holding several topics, split one out into its own page in that folder, and link it from the entry page with a label that says when to read it.
