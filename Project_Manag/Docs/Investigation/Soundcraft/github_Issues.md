# Investigation: SoundCraft's Own GitHub Issues

Checked whether other users of `storytold/soundcraft` had already published a voice/podcast
enhancement workflow, or hit problems that matter to `soundcraft.py`'s own chain
(high-pass, de-esser, compressor, maximizer via `soundcraft-cli run --cmd ... --bounce`).
Searched issues directly (`gh search issues`) rather than assuming; the repo has no
Discussions tab (`has_discussions: false`), so issues are the only public venue. 456 open
issues at the time of this search, 3567 stars.

*Status update 2026-12-04: #351, #549, #717 and #744 are now closed. The true-peak part of #351 continues as #1443 (open), and #872 and #873 are still open. Current state and newer issues: [release review](release_Review_2026_12.md). The table below is the 2026-10-22 snapshot.*

## No existing voice/podcast workflow to borrow

Searches for "podcast", "speech", and "denoise" returned zero issues. "voice" returned only
unrelated bugs (AAC codec edge cases, a pitch-detection panic, a recording-engine bandwidth
artifact). Nobody has filed or requested a voice-enhancement recipe here. Confirms there was
no shortcut past grounding `Descr/voice_Enhancement_Definition.md` in CrispVoice and
podcast-audio-lab instead, both external to SoundCraft.

## Issues that matter to our chain

| Issue | State | Relevance |
|---|---|---|
| [#266](https://github.com/storytold/soundcraft/issues/266) `mix.insert_params` silently succeeded with unknown parameter names | Closed, fixed (PR #342), **in our build** | Retroactively hardens the exact kind of mistake our own gotcha was: an unrecognized param key in `mix.insert_params` now errors instead of silently setting nothing. Aligns with this project's no-soft-fallbacks rule. |
| [#549](https://github.com/storytold/soundcraft/issues/549) `convert`/`run` silently ignore unknown, misspelled, or value-less CLI options | **Open**, fix unmerged (PR #677) | A different layer: raw `--flag` parsing, not JSON command params. `soundcraft.py` only passes `--cmd` and `--bounce`, both consumed correctly, so exposure is low today, but a hand-edited invocation could silently no-op rather than fail. Worth remembering if `soundcraft.py`'s argument list is ever changed by hand. |
| [#351](https://github.com/storytold/soundcraft/issues/351) Maximizer on the master: bounce not delay-compensated; ceiling is sample-peak, not true-peak | Delay fix (PR #409) **in our build**; true-peak ceiling **still open** | Our chain's `maximizer` sets `ceiling: -1`. The sample-count check already in `apply_soundcraft_chain` would have caught the delay bug if it recurred. The true-peak gap is real and unresolved: in the reporter's case a -1 ceiling measured -0.93 dBTP. Our SoundCraft-backend output may run slightly hotter in true peak than the ceiling implies. |
| [#717](https://github.com/storytold/soundcraft/issues/717) `bounce_mix`'s reported peak/true-peak/LUFS can describe the pre-clamp signal, not the file actually written | Open | Seen with 32-bit float input above ±1. We bounce at 24-bit and re-measure peak/LUFS ourselves in Python rather than trusting the CLI's JSON report (see `pedalboard_Dsp_Comparison.md`'s safe-shared-target method) — this turns out to have been the right call independent of why we originally did it. |
| [#873](https://github.com/storytold/soundcraft/issues/873) / [#872](https://github.com/storytold/soundcraft/issues/872) Feature requests: LUFS/true-peak normalize target and output sample rate for `bounce_mix` | Open | Confirms `bounce_mix` still can't loudness-normalize or resample on its own; the Python-side "safe shared target" LUFS matching stays necessary for as long as we compare variants, not a gap specific to our usage. |
| [#744](https://github.com/storytold/soundcraft/issues/744) No machine-readable command listing | Open | Confirms `soundcraft-cli commands`/`describe` (text output, already how `evaluation.md` discovered the plugin list) is still the only discovery mechanism; no structured schema to parse instead. |

## Agent skills: still nothing to copy

[#937](https://github.com/storytold/soundcraft/issues/937) ("Add support for opencode and
make them skills") was closed today as completed, but closed manually with no linked PR;
searching the current default branch's tree for `opencode`/`skill` paths found nothing in
`storytold/soundcraft` itself. [#162](https://github.com/storytold/soundcraft/issues/162)
("guide agent setup from the app") is still open and unimplemented. This confirms
`evaluation.md`'s earlier direct check: there is still no agent skill in this repo to copy
into `.claude/skills/`. `src/audio_enhancement/soundcraft.py` remains our own integration
point, not something upstream provides.

## What this changes

Nothing in `soundcraft.py` needed to change: the one gotcha we hit ourselves (#266's
underlying bug) is already fixed in the build we compiled, and the one open gap that bears on
our chain (#351's true-peak ceiling) is a measurement caveat, not a crash or silent data loss.
Noted here rather than acted on, consistent with not promoting or re-tuning this backend yet.
