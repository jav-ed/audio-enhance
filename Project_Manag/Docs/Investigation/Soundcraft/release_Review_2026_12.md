# Investigation: SoundCraft v0.15 to v0.21 Review (2026-12-04)

What changed in SoundCraft between the build this project last used (v0.15.0, commit `7169dc4`, 2026-10-31) and the build installed on 2026-12-04 (v0.21.0, commit `0eff297`), judged only by whether it matters for speech enhancement. Sources: the release notes of v0.16.0 to v0.21.0, the plugin sources in `crates/dsp/src/plugins/` of the `artcraft` repository's SoundCraft clone, a GitHub issue search, and a web search.

## Verdict

Useful polish, no game changer for voice. Most of the six releases are DAW work: editing, MIDI, score, video, packaging, plugin hosting and self-update. Nothing new does denoising, dereverb, loudness normalization or true-peak limiting, the gaps that would matter most to us. SoundCraft stays an optional, secondary backend. The proposed workflow (see `../Voice_Workflow/linker_Voice_Workflow.md`) does not depend on it.

## Changes that matter to us

| Change | Version | Why it matters |
|---|---|---|
| `soundcraft-cli commands --json` lists every command with its parameters (#744, PR #1372) | v0.17 | A structured command list to diff after each update, so a renamed command or parameter is caught before `soundcraft.py` breaks. |
| CLI prints logged warnings and errors to stderr (PR #1305) | v0.17 | `soundcraft.py` already raises on non-zero exit with stderr. Warnings are now visible too. |
| `convert`/`run` reject unknown or misspelled options (#549, closed 2026-10-24) | in our build | The flag-parsing trap noted in `github_Issues.md` is gone. |
| Bounce report matches the file actually written (#717, closed 2026-12-04) | in our build | We already re-measure in Python, so this is confirmation, not a change. |
| `audiosuite.process` states which plugin ids it accepts (PR #1302) | v0.17 | Offline, per-clip processing with built-in plugins: an alternative to inserts plus bounce. |
| Hosted VST3/CLAP plugins are told they render offline (PR #1290) | v0.17 | Third-party plugins (for example a CLAP denoiser) could run headless at full quality. Not tried; adds a dependency. |
| `channel_strip` plugin: input trim, gate, compressor, 3-band EQ with high-pass, output | present in v0.21 | One insert instead of four. Its compressor and EQ are the same code as the separate plugins, so no new sound. |
| `saturator` plugin: smooth tanh waveshaper with an asymmetry control for even harmonics | present in v0.21 | The one new tool aimed at **warmth**. A very light setting could add density. Our source is already warm (see `../Voice_Workflow/diagnosis.md`), so it is an option to listen to, not a default. |
| Built-in Frequency Shifter | v0.21 | Not relevant. |

## Still missing (open upstream issues, checked 2026-12-04)

- [#1443](https://github.com/storytold/soundcraft/issues/1443): the maximizer's ceiling is still sample-peak, not true-peak. Confirmed in `dynamics.rs`. Our chain keeps a Python true-peak check after it.
- [#873](https://github.com/storytold/soundcraft/issues/873): `bounce_mix` cannot normalize to a LUFS target. [#872](https://github.com/storytold/soundcraft/issues/872): it cannot choose an output sample rate.
- [#1411](https://github.com/storytold/soundcraft/issues/1411): noise reduction with a learned noise print. [#1217](https://github.com/storytold/soundcraft/issues/1217): AI voice isolation as an AudioSuite process. [#1746](https://github.com/storytold/soundcraft/issues/1746): AI stem separation. All are requests, with no code yet.
- [#1633](https://github.com/storytold/soundcraft/issues/1633): live LUFS and true-peak meter; GUI only, irrelevant headless.
- [#870](https://github.com/storytold/soundcraft/issues/870): master `mix.trim` has no effect. Relevant only if a chain ever relies on master trim; `soundcraft.py` does not.

## Community material

- **GitHub:** no issue or discussion describes a voice, podcast or speech-enhancement workflow (searched "podcast", "speech", "voice", "dialogue", "loudness", "denoise", "de-esser"). The repository has no Discussions tab.
- **Web:** no blog post or tutorial about using SoundCraft for voice. The project's README and one general overview article ([pasqualepillitteri.it](https://pasqualepillitteri.it/en/news/23909/soundcraft-guide-free-pro-tools-alternative), about v0.7) were the only SoundCraft-specific results.
- **Gap = opportunity:** nobody has published how to process spoken word with SoundCraft, or with an open-source chain built on its plugins. A write-up of this investigation would be the first.
