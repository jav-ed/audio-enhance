# Investigation: SoundCraft Integration

What we actually did with SoundCraft, once [evaluation.md](evaluation.md) judged the tool
itself worth trying: real runs, a real gotcha, a listening verdict, and real code.

## First real run (2026-10-22)

Built a chain on the same `test.wav` clip used for the Pedalboard comparison: `eq_7band`
(high-pass only, 80 Hz, to match the current chain's cutoff) into `de_esser` (defaults) into
`compressor` (threshold -10dB, ratio 4, attack 5ms, release 50ms, knee 18dB, to match the
current chain's compressor) into `maximizer` (ceiling -1dB, no input drive). Bounced via
`file.bounce_mix`.

Measured (soundcraft's own `bounce_mix` report, cross-checked with `pyloudnorm`, the two agree
within 0.05 LU): -18.33 LUFS, -5.06 dBFS true peak, 50.9s, matching the source duration exactly
(no drift or truncation). Gain-matched afterward to -16 LUFS for a fair listening comparison
against the Pedalboard variant, same as that file.

### A real gotcha, not just a design read

`mix.insert`'s inline `params` field silently ignored a JSON boolean (`"hpf_on": true` did
nothing; the parameter stayed at its default 0.0/off with no error). The documented
`mix.insert_params` command, called separately with a numeric `1` instead of `true`, worked
and the high-pass audibly changed the bounce's peak level. Their own docs promise
`mix.insert_params` errors on "non-numeric values," which held, but `mix.insert`'s inline
params accepted and silently dropped a non-numeric one instead of erroring. Not a correctness
bug in the DSP itself, but a real scripting trap: every toggle parameter needs a numeric
`1`/`0`, never a JSON boolean, and `mix.insert`'s inline params should not be trusted for
toggles without reading back `session.inspect` to confirm. `soundcraft.py` always uses the
`mix.insert_params` form for the high-pass toggle, not the inline one, because of this.

Also: the session's main bus defaults to stereo, so `bounce_mix` on a mono track renders a
dual-mono stereo file, not a true mono file. Harmless for listening or LUFS measurement here
(both channels identical), but it is why `soundcraft.py` folds the bounce back down to mono
itself rather than trusting the file to already be mono.

## Listening verdict and re-run on the real microphone

Confirmed good in the 2026-10-22 listening test (alongside the current pipeline; Pedalboard
was rejected), on both the old-mic clip and, re-run afterward, the real new-microphone
recording. Full numbers are in `../Dsp_Alternatives/pedalboard_Dsp_Comparison.md`, since that file already owns
the loudness-matching methodology this comparison depends on.

## Wired into the real CLI (2026-10-22)

No longer an ad hoc scratch script. `src/audio_enhancement/soundcraft.py` runs the same chain
(high-pass, de-esser, compressor, maximizer) through `soundcraft-cli` as a proper,
dependency-injected secondary backend behind `EnhancementPipeline`, selectable with
`--filter-backend soundcraft` (renamed `--chain soundcraft` on 2026-12-05, when the voice chain became the default). `python` (the existing hand-rolled chain) stayed the default;
nothing about existing behavior changed. Verified end to end through the real `audio-enhance`
CLI on the new-mic recording, not just through unit tests: mono float32 output, correct
sample rate and sample count, peak safely under the maximizer's ceiling.

`soundcraft-cli` is found via `shutil.which`, the same pattern `media/video.py` already uses
for `ffmpeg`/`ffprobe`/`mediainfo`; it is not vendored or path-hardcoded, so a fresh machine
needs it installed onto `PATH` once (see `Project_Manag/Docs/Setup/soundcraft_Install.md`).

## Still open

Still just the fixed chain from the first run, not yet informed by
`Project_Manag/Docs/Descr/voice_Enhancement_Definition.md`'s finding that we have not
diagnosed what is specifically wrong with our own recordings. Promotion to default is not
planned or assumed; see the standing constraint in
`Project_Manag/Live_Working/open_Issues.md`. [GitHub issues research](github_Issues.md) is
done: no one has published a voice/podcast workflow against this tool, and the one open
upstream issue that bears on this chain (the maximizer's ceiling being sample-peak, not
true-peak) is a measurement caveat, not something that needed a code change here.
