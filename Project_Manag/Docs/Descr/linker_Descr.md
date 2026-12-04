# Description

What this repo does and what its core concepts mean: supported media, batch boundaries, and
(since 2026-10-22) what "enhance the voice" is actually supposed to achieve. Not where the DSP
investigation's own findings live; that is `Investigation/`.

## Docs

- [Project scope and supported media](project_Overview.md): supported WAV and video inputs,
  batch boundaries, output formats, and the separation between production code and historical
  experiments.
- [Voice enhancement definition](voice_Enhancement_Definition.md): what "enhance the voice"
  breaks down into, grounded in published audio-engineering practice and two directly relevant
  open-source projects (CrispVoice, podcast-audio-lab), plus a scannable table of which stages
  this project has, is missing, and where. Read this before picking filters or models.
