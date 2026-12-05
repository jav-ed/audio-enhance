# SoundCraft

Everything about evaluating and using `storytold/soundcraft` as a secondary, opt-in DSP
backend (`--chain soundcraft`; `--filter-backend soundcraft` until 2026-12-05). Split from one growing file (2026-10-22) because the
tool survey, what we actually did with it, and community research are genuinely separate
questions that will each keep growing. How to drive `soundcraft-cli` in general (commands,
plugins, traps) is in the `Artcraft` skill; these pages hold only this project's findings.

## Docs

- [Evaluation](evaluation.md): what the tool is, its built-in processors read from source, its
  headless automation surface, build status, and known bugs and agent-skill availability
  checked directly rather than assumed.
- [Integration](integration.md): the first real run and the scripting gotcha it found, the
  2026-10-22 listening verdict, and how it is wired into `src/audio_enhancement/soundcraft.py`
  as a real, tested, opt-in backend.
- [Release review v0.15 to v0.21](release_Review_2026_12.md): what six releases in one month
  changed that matters for voice (machine-readable command list, stricter CLI, offline
  rendering of hosted plugins, `channel_strip`, `saturator`), what is still missing (true-peak
  maximizer, LUFS bounce target, any denoiser), and the finding that nobody has published a
  voice workflow for it.
- [GitHub issues research](github_Issues.md): whether other users had already published a
  voice/podcast workflow (no), and which of SoundCraft's own open issues bear on our chain
  (the maximizer's true-peak ceiling gap, mainly).
