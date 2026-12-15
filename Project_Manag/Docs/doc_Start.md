# doc_Start

*This `doc_Start.md` is the docs entry point, structured so an agent can quickly decide what to read and what to skip. It opens with a short summary of the repo and key entry-point files, then routes to each topic area through labeled links. Open a linker only when the task calls for it; the labels are written to make that decision possible without clicking.*

Audio Enhancement is a Rust CLI, `audio-enhance`, for batch-processing speech in WAV recordings and video files, plus measuring results (`analyze`) and listening pages (`compare`). Both media paths share one mono voice chain: Natural, with optional DPDFNet noise removal and tone restoration. Audio_Enhance_Docs owns the public site and uses the browser engine built here. It replaced the Python CLI on 2026-12-05; that code is in git history.

Entry points:

- `Rust/audio_enhance/src/cli.rs`: every command and option, with the help text.
- `Rust/audio_enhance/src/enhance/`: batch planning, output safety, source deletion, and the chain's order.
- `Rust/voice_dsp/src/lib.rs`: the voice chain as a library (denoise, restore, filters, dynamics, loudness, true peak).
- `Rust/audio_enhance/install.sh`: build, install, update, models, man pages, completion.

## Docs

- [Repository responsibilities](Descr/responsibility.md): which changes also need a browser build, public docs or new listening examples.
- [CLI architecture, shared pipeline, and media adapters](Architecture/linker_Architecture.md): the Rust CLI's module ownership, and how single-file detection and explicit audio/video batches converge on one normalized signal-processing core, including module ownership and output flow, plus the `analyze` command that measures files against the voice-workflow goal and the `compare` command that builds a listening page with waveforms.
- [Project scope, supported media, and what voice enhancement means](Descr/linker_Descr.md): supported WAV and video inputs, batch boundaries, output formats, where the code lives, and the grounded definition of "enhance the voice" the DSP investigation works against.
- [Decisions](Decisions/linker_Decisions.md): Natural (2026-12-15), the earlier choices and their reasons: the processing, safety and tooling policy (explicit input type and denoising choice, output safety, one chain, speech only and never recitation) and the noise model (DPDFNet-8 with tone match and pause reducer, `--fast` with DPDFNet-2).
- [Brand](Brand/linker_Brand.md): how the project speaks: the voice file with the rules for the CLI's help, its error messages, the comparison page and these docs. Read it before writing any text a person reads.
- [Install, update and command usage](Setup/linker_Setup.md): installing and updating the Rust CLI with `install.sh` (versioned copies, symlink, checksummed models, man pages, completion), video system tools, recording and export settings, the commands with examples, and where `soundcraft-cli` for evaluations comes from.
- [DSP quality investigation and voice workflow](Investigation/linker_Investigation.md): whether the first, Python chain was good, and what SoundCraft and Pedalboard offer as alternatives. It ends in the 2026-12-04 voice workflow: the goal with pass lines, a diagnosis of our recording, options, a recommended chain, a five-candidate scorecard, and bugs found in the default chain. Also the 2026-12-05 Rust port: parity with the approved chain, the DPDFNet-8 benchmark (cores and GPU), and the runtime options for an Android app. And the 2026-12-05 noise model test: DeepFilterNet 3 against DPDFNet on our takes, with the recommendation, and the 2026-12-07 recitation test that showed the chain is for speech only.
- [External research area](Research/linker_Research.md): summaries of outside publications for our use; currently the DPDFNet paper (2026), a DeepFilterNet successor and candidate for our noise removal.
- [Active risks and follow-ups](../Live_Working/open_Issues.md): the listening checks still owed (a long take at its segment join, -16 or -14 LUFS), a CFR video end to end, the German take, the Quran app, and speed.

## Repo References

- [Internal repo paths](Setup/internal_Repo_Paths.md): the first-party shortcuts with their paths on `javPc`: `artcraft` (builds and installs `soundcraft-cli`, holds SoundCraft's source and the `artcraft` skill), and the Quran app's three repos `Quran_Code`, `Quran_Assets` (licences and permissions) and `Quran_Hosting`; the recitation test and the inserted-opening check live on in `Quran_Code`.
- [External reference repos](Setup/repos_List.md): HushMic (source of the denoiser crate), DeepFilterNet (the former model), and CrispVoice and podcast-audio-lab as research reference for voice enhancement, all under `/Repos/`; the build never uses these checkouts directly. SoundCraft's source lives in the `artcraft` repository, see [SoundCraft install](Setup/soundcraft_Install.md).
