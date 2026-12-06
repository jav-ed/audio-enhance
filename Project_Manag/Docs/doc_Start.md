# doc_Start

*This `doc_Start.md` is the docs entry point, structured so an agent can quickly decide what to read and what to skip. It opens with a short summary of the repo and key entry-point files, then routes to each topic area through labeled links. Open a linker only when the task calls for it; the labels are written to make that decision possible without clicking.*

Audio Enhancement is a Rust CLI, `audio-enhance`, for batch-processing speech in WAV recordings and video files, plus measuring results (`analyze`) and listening pages (`compare`). Both media paths share one mono voice chain: DPDFNet noise removal with the voice's tone restored, then chain E. It replaced the Python CLI on 2026-12-05; that code is in git history.

Entry points:

- `Rust/audio_enhance/src/cli.rs`: every command and option, with the help text.
- `Rust/audio_enhance/src/enhance/`: batch planning, output safety, source deletion, and the chain's order.
- `Rust/voice_dsp/src/lib.rs`: the voice chain as a library (denoise, restore, filters, dynamics, loudness, true peak).
- `Rust/audio_enhance/install.sh`: build, install, update, models, man pages, completion.

## Docs

- [CLI architecture, shared pipeline, and media adapters](Architecture/linker_Architecture.md): the Rust CLI's module ownership, and how single-file detection and explicit audio/video batches converge on one normalized signal-processing core, including module ownership and output flow, plus the `analyze` command that measures files against the voice-workflow goal and the `compare` command that builds a listening page with waveforms.
- [Project scope, supported media, and what voice enhancement means](Descr/linker_Descr.md): supported WAV and video inputs, batch boundaries, output formats, the separation between production code and historical experiments, and the grounded definition of "enhance the voice" the DSP investigation works against.
- [Processing, safety, and tooling decisions](Decisions/processing_Policy.md): the implemented policies for single-file detection, input level (hot float input is fitted, not rejected), the high-pass as a rumble cut only, explicit folder media type, denoising choice, mono output, collision prevention, CPU execution, source deletion, one chain with `--fast` for DPDFNet-2 and `--target-lufs` for its loudness, and why the Python CLI and its `classic` and `soundcraft` chains went.
- [Noise model decision](Decisions/noise_Model.md): why the voice chain moved from DeepFilterNet 3 to DPDFNet-8 with a per-recording tone match and a pause reducer, and dropped chain E's mud cut (2026-12-05, chosen by listening, in the Rust CLI), the faster DPDFNet-2 option, what was tried and rejected, and what the switch cost and removed.
- [Install, update and command usage](Setup/linker_Setup.md): installing and updating the Rust CLI with `install.sh` (versioned copies, symlink, checksummed models, man pages, completion), video system tools, recording and export settings, the commands with examples, and where `soundcraft-cli` for evaluations comes from.
- [DSP quality investigation and voice workflow](Investigation/linker_Investigation.md): whether `filters.py`'s own chain is good, and what SoundCraft and Pedalboard offer as alternatives. It ends in the 2026-12-04 voice workflow: the goal with pass lines, a diagnosis of our recording, options, a recommended chain, a five-candidate scorecard, and bugs found in the default chain. Also the 2026-12-05 Rust port: parity with the approved chain, the DPDFNet-8 benchmark (cores and GPU), and the runtime options for an Android app. And the 2026-12-05 noise model test: DeepFilterNet 3 against DPDFNet on our takes, with the recommendation.
- [External research area](Research/linker_Research.md): summaries of outside publications for our use; currently the DPDFNet paper (2026), a DeepFilterNet successor and candidate for our noise removal.
- [Active risks and follow-ups](../Live_Working/open_Issues.md): the listening checks still owed (the Rust output, `--fast`, long parallel files), the Arabic and German takes, the Quran app, and the open DSP-quality questions.

## Repo References

- [Internal repo paths](Setup/internal_Repo_Paths.md): the first-party shortcuts with their paths on `javPc`: `artcraft` (builds and installs `soundcraft-cli`, holds SoundCraft's source and the `Artcraft` skill), and the Quran app's three repos `Quran_Code`, `Quran_Assets` (licences and permissions) and `Quran_Hosting`, for cleaning old recitations.
- [External reference repos](Setup/repos_List.md): HushMic (source of the denoiser crate), DeepFilterNet (the former model), and CrispVoice and podcast-audio-lab as research reference for voice enhancement, all under `/Repos/`; the build never uses these checkouts directly. SoundCraft's source lives in the `artcraft` repository, see [SoundCraft install](Setup/soundcraft_Install.md).
