# Repository responsibilities

Audio-enhance has one processing implementation shared by the command line and the browser.

## Audio_Enhance_Cli_Code

- Owns the CLI, installer, library and engineering docs. See the [audio pipeline](../Architecture/audio_Pipeline.md) and [processing decisions](../Decisions/linker_Decisions.md).
- Owns the browser engine, its Rust adapter and its build. See [Browser](../../../Browser/README.md). After a chain change, rebuild the browser files and check the same speech through the native and WebAssembly paths.

## Audio_Enhance_Docs

Owns the public site, its copy of the engine, listening figures and release. Its entry point is `Project_Manag/Docs/doc_Start.md`. A processing change also affects the voice-chain guide, CLI examples, Analyze readings and hosted recordings. The site imports the engine with `Code/Engine/sync_Engine.sh` and documents the hosting handoff in `Project_Manag/Docs/Architecture/audio_Path.md`.

Record a processing decision here and update its public explanation and examples in the site repository.
