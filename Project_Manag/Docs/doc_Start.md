# doc_Start

*This `doc_Start.md` is the docs entry point, structured so an agent can quickly decide what to read and what to skip. It opens with a short summary of the repo and key entry-point files, then routes to each topic area through labeled links. Open a linker only when the task calls for it; the labels are written to make that decision possible without clicking.*

Audio Enhancement is an installed Python CLI for batch-processing speech in WAV recordings and video files. Both media paths share one normalized mono enhancement pipeline, while strict adapters own format-specific decoding and output.

Entry points:

- `src/audio_enhancement/cli.py`: `audio-enhance audio` and `audio-enhance video` command contract.
- `src/audio_enhancement/batch.py`: batch preflight, pipeline reuse, output handling, and deletion-after-success policy.
- `src/audio_enhancement/pipeline.py`: media-independent mono, optional DeepFilterNet, and filter-chain coordination.
- `pyproject.toml`: installable command, Python and dependency bounds, uv configuration, and CPU-only Torch source.

## Docs

- [CLI architecture, shared pipeline, and media adapters](Architecture/linker_Architecture.md): how single-file detection and explicit audio/video batches converge on one normalized signal-processing core, including module ownership and output flow, plus the `analyze` command that measures files against the voice-workflow goal and the `compare` command that builds a listening page with waveforms.
- [Project scope, supported media, and what voice enhancement means](Descr/linker_Descr.md): supported WAV and video inputs, batch boundaries, output formats, the separation between production code and historical experiments, and the grounded definition of "enhance the voice" the DSP investigation works against.
- [Processing, safety, and tooling decisions](Decisions/processing_Policy.md): the implemented policies for single-file detection, input level (hot float input is fitted, not rejected), the high-pass as a rumble cut only, explicit folder media type, denoising choice, mono output, collision prevention, CPU execution, uv, source deletion, and the chain choice (`--chain voice` is the default since 2026-12-05, `--target-lufs` for its loudness, `classic` the former chain, `soundcraft` experimental).
- [Noise model decision](Decisions/noise_Model.md): why the voice chain moves from DeepFilterNet 3 to DPDFNet-8 with a per-recording tone match and a pause reducer, and drops chain E's mud cut (2026-12-05, chosen by listening, not built yet), what was tried and rejected, and what the switch costs and removes.
- [uv setup, SoundCraft install, and command usage](Setup/linker_Setup.md): Python 3.12 environment creation, optional DeepFilterNet installation, video system tools, Audacity export requirements, exact CLI commands, and where `soundcraft-cli` is installed from (the `artcraft` repository, built from source) and how to update it.
- [DSP quality investigation and voice workflow](Investigation/linker_Investigation.md): whether `filters.py`'s own chain is good, and what SoundCraft and Pedalboard offer as alternatives. It ends in the 2026-12-04 voice workflow: the goal with pass lines, a diagnosis of our recording, options, a recommended chain, a five-candidate scorecard, and bugs found in the default chain. Also the 2026-12-05 Rust port: parity with chain E, a 1 to 30 minute benchmark, and the runtime options for an Android app. And the 2026-12-05 noise model test: DeepFilterNet 3 against DPDFNet on our takes, with the recommendation.
- [External research area](Research/linker_Research.md): summaries of outside publications for our use; currently the DPDFNet paper (2026), a DeepFilterNet successor and candidate for our noise removal.
- [Active risks and follow-ups](../Live_Working/open_Issues.md): remaining real-video validation, performance measurement, compatibility-wrapper cleanup, experiment isolation, and the open DSP-quality investigation.

## Repo References

- [Internal repo paths](Setup/internal_Repo_Paths.md): the first-party shortcut `artcraft` (builds and installs `soundcraft-cli`, holds SoundCraft's source and the `Artcraft` skill) with its path on `javPc`.
- [External reference repos](Setup/repos_List.md): DeepFilterNet source reference, plus CrispVoice and podcast-audio-lab as research reference for voice enhancement, all under `/Repos/`; runtime behavior uses the locked PyPI package or the installed `soundcraft-cli`, never these checkouts directly. SoundCraft's source lives in the `artcraft` repository, see [SoundCraft install](Setup/soundcraft_Install.md).
