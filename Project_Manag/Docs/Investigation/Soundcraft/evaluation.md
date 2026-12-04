# Investigation: SoundCraft Evaluation

Evaluating `storytold/soundcraft` as a possible replacement for the hand-rolled compressor,
limiter, and normalize stages in `filters.py`, or for stages we do not have at all today
(de-essing, gating, parametric EQ). Originally cloned at `Repos/soundcraft`; the source and
the installed binary now come from the `artcraft` repository, see
`Project_Manag/Docs/Setup/soundcraft_Install.md`. What we actually did with it, once built, is in
[integration.md](integration.md); this file is the survey of the tool itself.

## What it is

A clean-room, pure-Rust digital audio workstation (MIT OR Apache-2.0), pre-alpha. It is not a
plugin library: it is a full DAW with an Edit window, Mix window, MIDI, video, and surround
support. The parts relevant to us are its built-in DSP processors and its headless automation
surface; the rest (multitrack editing, hardware I/O, MIDI devices, session interchange) is out
of scope for a batch speech-enhancement CLI.

## Built-in processors relevant to speech enhancement

Read directly from `crates/dsp/src/plugins/dynamics.rs` and `eq.rs`, not just the docs:

- `compressor`: log-domain soft-knee gain computation, real exponential attack/release
  ballistics (not linear ramps), optional sidechain high-pass, optional lookahead, a dedicated
  limiter mode (ratio forced to 1000:1), makeup gain, dry/wet mix.
- `expander_gate`: downward expander with hold time. We have nothing like this today; it would
  help with breath noise and room tone between phrases.
- `de_esser`: dynamic-EQ design. A sidechain high-pass detects sibilance energy above a chosen
  frequency and dips a high shelf only while it is triggered, flat at rest. We have no
  de-essing today.
- `maximizer`: a true lookahead brickwall limiter (min-hold over a window, then a moving
  average for smoothing). This is more correct than our own limiter in `filters.py`, which has
  no smoothing after its sliding-window peak detector and could in principle produce an
  audible step at a window boundary (not yet observed on real audio, just a design risk).
- `eq_7band`: full parametric channel EQ (switchable-slope HPF and LPF, low shelf, three
  parametric mid bands, high shelf). Comparable in depth to a real channel strip.

All of this reads as competent, standard DSP engineering, not a toy implementation.

## Headless automation surface

Three ways to drive it without the GUI:

- `soundcraft-cli run --demo --cmd '<command>={...json...}' --bounce out.wav`: one-shot,
  scriptable from a shell, what we would use for a batch CLI. This is what
  `src/audio_enhancement/soundcraft.py` actually uses; see `integration.md`.
- `soundcraft-cli mcp [--demo]`: speaks MCP over stdio. Decided against using this path for
  our purposes (2026-10-22); a one-shot CLI call fits a batch pipeline better than a
  persistent MCP session.
- `soundcraft --control <port>` plus `soundcraft-cli app --port <port> <command>`: drives a
  running desktop app instance. Not relevant to a headless batch tool.

`bounce_mix` reports peak, true peak, and integrated LUFS directly, which would fold
measurement into the same step as rendering.

## Build status

Builds clean from source with the Rust toolchain already on this machine (cargo 1.98.1, above
the project's stated minimum). `cargo build --release -p soundcraft-cli` succeeds without
building the desktop UI crate. Produces `soundcraft-cli` (confirmed: `SoundCraft CLI 0.11.0`).
No prebuilt release was used; building from source worked directly. The desktop GUI
(`-p soundcraft`) was also built and installed for manual, interactive use; it is not used by
any code in this project, which only shells out to `soundcraft-cli`. Since 2026-11-01 both
are built and installed by the Artcraft update script (since 2026-12-04 `just update soundcraft` in the `artcraft` repository) instead of from
`Repos/soundcraft`; see `Project_Manag/Docs/Setup/soundcraft_Install.md`.

## Known bugs: checked, not just assumed clean

`docs/gaps.md` (their own tracked shortfall list, last reviewed 2026-10-18) lists roughly 25
open correctness bugs in features marked done. Read the list by category: editing, clip and
session, automation, mix and bounce, playback, MIDI, import, CLI, MCP, web, Clip List, plugin
view, shortcuts, launch, Linux. None are filed specifically against the dynamics or EQ DSP
code. `docs/plugin-parity.md` is explicit that plugin fidelity against any reference is
unmeasured, which is a gap in verification, not a report of a known defect.

## Agent skills: checked, none found

Asked (2026-10-22) whether SoundCraft ships a Claude/agent Skill (a `SKILL.md`-style file)
that could be copied into this project's `.agents/skills/`. Searched the full clone for
`SKILL.md` and for the word "skill" in any Markdown file: no matches. It ships `AGENTS.md` and
`CLAUDE.md` files that are instructions for contributors working on SoundCraft itself, not a
packaged skill for using it from another project. Nothing to copy.
