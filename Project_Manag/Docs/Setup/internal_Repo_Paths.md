# Setup: Internal Repo Paths

This file records stable shortcut names for first-party repositories and their host-scoped checkout paths. Always verify the current hostname (the `remote-helper` skill) before relying on an absolute path from this file. DeepFilterNet and the other third-party clones belong in [external reference repos](repos_List.md), not here.

## Repo Shortcuts

| Shortcut | Full path on `javPc` | Use |
|---|---|---|
| `Audio_Enhance_Docs` | `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/02_Online_Presence/05_Content/02_Audio/05_Audio_Enhancement/Audio_Enhance_Docs` | Public site, browser engine distribution and listening examples. |
| `artcraft` | `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/02_Online_Presence/05_Content/04_Artcraft` | Builds and installs `soundcraft-cli` from source (`just update soundcraft`), holds the SoundCraft clone under `Repos/soundcraft/`, and develops the `artcraft` skill. See [SoundCraft install](soundcraft_Install.md). |
| `Quran_Code` | `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/01_Projects/03_Apps/02_Quran/01_Quran_Code` | The Quran app Tatmain (Kotlin Multiplatform, Android and iOS), a possible user of this voice chain for old recitations. Its docs start at `Project_Manag/Docs/doc_Start.md`; its `Investigation/Rust_Delivery/` holds the native-pack experiment. |
| `Quran_Assets` | `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/01_Projects/03_Apps/02_Quran/02_Quran_Assets` | The app's media, their licences and the permission register: what we may do with a reciter's audio, including publishing a cleaned version. |
| `Quran_Hosting` | `/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/01_Projects/03_Apps/02_Quran/03_Quran_Hosting` | How the app's files are compressed, served and released; where centrally cleaned recitations would be hosted. |

## Clones on other machines

| Host | Path | Use |
|---|---|---|
| `g12` | `~/Desk/Code/02_Online_Presence/05_Content/02_Audio/05_Audio_Enhancement/Audio_Enhance_Cli_Code` (target `g12:Desk/Code/02_Online_Presence/05_Content/02_Audio/05_Audio_Enhancement/Audio_Enhance_Cli_Code`; g12's `~/Desk/Code` mirrors javPc's `1_Code`) | Codex workers on the server, through the `codex-worker` skill's `codex_host.sh`: for now a push-only clone without a remote (this repository is on GitHub, not Forgejo), updated with `sync`, changes brought back with `pull`. Light work only; every turn is capped at 3 GB of RAM. |
