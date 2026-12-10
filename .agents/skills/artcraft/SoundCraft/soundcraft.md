# SoundCraft

An audio workstation (a clean-room take on Pro Tools), driven headlessly through `soundcraft-cli`. Proven use so far: running a chain of built-in plugins over a WAV and bouncing the result, as one batch step. Checked on v0.21.0 (2026-12-04). Installing and the general discovery commands are in `SKILL.md`.

## Processing a file in one call

```sh
soundcraft-cli run \
  --cmd 'session.new={"sample_rate": 48000, "bit_depth": 24, "template": "blank"}' \
  --cmd 'file.import_audio={"path": "/abs/in.wav"}' \
  --cmd 'mix.insert={"track": "in", "slot": 0, "plugin": "eq_7band"}' \
  --cmd 'mix.insert_params={"track": "in", "slot": 0, "params": {"hpf_on": 1, "hpf_freq": 80}}' \
  --cmd 'mix.insert={"track": "in", "slot": 1, "plugin": "compressor", "params": {"threshold": -18, "ratio": 2.5}}' \
  --bounce out.wav
```

- The imported track is named after the file's stem (`in.wav` becomes track `in`).
- `run` prints each command's JSON result on one line, then bounces. A non-zero exit means failure; warnings and errors go to stderr. Unknown or misspelled CLI options are rejected.
- Set toggles with `1`/`0` through `mix.insert_params`, never with JSON `true`/`false`: see [Traps and limits](traps.md).
- For a long chain, `soundcraft-cli script <file>` runs one `ID JSON` command per line.
- Other CLI commands: `info` (a file's format as JSON), `convert` (resample, bit depth, normalize), `commands --json` and `describe <id>` (every engine command with its parameters), `plugins` (plugin ids). An MCP server (`mcp`) and a control channel for a running app (`app`) exist too; for batch work, a one-shot `run` fits better.

## More

- [Built-in plugins](plugins.md): which plugins matter for voice and audio cleanup (EQ, compressor, de-esser, expander/gate, channel strip, saturator, maximizer), what each does, and the source file in the clone where its exact parameters are defined, since `plugins` lists ids only. Read it before choosing or configuring a plugin.
- [Traps and limits](traps.md): scripting traps that fail silently (JSON booleans, a stereo bounce from a mono track) and open upstream gaps that matter for loudness and cleanup work (sample-peak maximizer, no LUFS target on bounce, no denoiser). Read it before relying on a chain's output level, channel count or peak safety.
