# doc_Start

*This `doc_Start.md` is the docs entry point, structured so an agent can quickly decide what to read and what to skip. It opens with a short summary of the repo and key entry-point files, then routes to each topic area through labeled links. Open a linker only when the task calls for it; the labels are written to make that decision possible without clicking.*

Audio Enhancement is an installed Python CLI for batch-processing speech in WAV recordings and video files. Both media paths share one normalized mono enhancement pipeline, while strict adapters own format-specific decoding and output.

Entry points:

- `src/audio_enhancement/cli.py`: `audio-enhance audio` and `audio-enhance video` command contract.
- `src/audio_enhancement/batch.py`: batch preflight, pipeline reuse, output handling, and deletion-after-success policy.
- `src/audio_enhancement/pipeline.py`: media-independent mono, optional DeepFilterNet, and filter-chain coordination.
- `pyproject.toml`: installable command, Python and dependency bounds, uv configuration, and CPU-only Torch source.

## Docs

- [CLI architecture, shared pipeline, and media adapters](Architecture/linker_Architecture.md): how single-file detection and explicit audio/video batches converge on one normalized signal-processing core, including module ownership and output flow.
- [Project scope and supported media](Descr/project_Overview.md): supported WAV and video inputs, batch boundaries, output formats, and the separation between production code and historical experiments.
- [Processing, safety, and tooling decisions](Decisions/processing_Policy.md): the implemented policies for single-file detection, explicit folder media type, denoising choice, mono output, collision prevention, CPU execution, uv, and source deletion.
- [uv setup and command usage](Setup/linker_Setup.md): Python 3.12 environment creation, optional DeepFilterNet installation, video system tools, Audacity export requirements, and exact CLI commands.
- [External research area](Research/linker_Research.md): owner for lightweight external findings; no research notes are currently recorded.
- [Active risks and follow-ups](../Live_Working/open_Issues.md): remaining real-video validation, performance measurement, compatibility-wrapper cleanup, and experiment isolation.

## Repo References

- [Internal repo paths](Setup/internal_Repo_Paths.md): first-party repo shortcut names and host-scoped checkout paths; this project currently has no cross-repo path dependency.
- [External reference repos](Setup/repos_List.md): optional DeepFilterNet source reference under `/Repos/`; runtime denoising uses the locked PyPI package instead.
