# Comparison: The Listening Page

`src/audio_enhancement/compare/` builds a listening page for several versions of one recording, so the owner can hear and see the difference before a chain changes. It replaces the hand-written pages of earlier rounds: the 2026-10-22 page had waveforms through wavesurfer.js from a CDN, while the 2026-12-04 page had none. It never processes audio. Every number on the page comes from the [analysis module](analysis.md).

## The command

```bash
uv run audio-enhance compare 1_Edit/a.wav 1_Edit/b.wav --reference voice.wav --out Compare
uv run audio-enhance compare a.wav b.wav --reference voice.wav --out Compare --replace \
  --title "EQ test" --describe 'a=Default chain' --describe 'b=Brighter EQ'
```

It takes 2 to 9 versions, counting the reference (keys 1 to 9 select them). Each version is named after its file name without the extension, and `--describe NAME=TEXT` adds a line under it. Open `Compare/index.html` in a browser. A script that wants other names calls `build_comparison` with `Version(path, name, description)` entries, as `Scratch/Audio_Comparison/render_Workflow_Candidates.py` does.

## The page

- **One player:** switching versions keeps the moment. Space plays or pauses, the arrow keys skip 5 s, and blind mode shuffles the versions and hides their names and the scorecard.
- **The active version:** its waveform, with momentary loudness (400 ms, LUFS) drawn over it and dashed lines at the listening level and -40 LUFS. Hovering shows the loudness at that moment, and a click seeks.
- **All versions:** one waveform row each, on one time axis. A click switches to that version at that moment. Noise in the pauses shows as a fuzzy band instead of a flat line.
- **Scorecard:** what `audio-enhance analyze` reports, measured on the files themselves, with pass or fail per goal criterion. Hovering a tag shows each check.
- **Verdict:** pick the best version, add notes and copy the result as text to paste into the chat or into `results.md`.

## What the folder holds

| Path | What |
|---|---|
| `index.html` | The page. The data is embedded, so it opens from disk without a server or network. |
| `listen/NN_<name>.wav` | 16-bit listening copies, all at one shared loudness. |
| `comparison.json` | The same data as the page: measurements, checks, waveform points. It also marks the folder as a comparison. |

**Shared listening level:** -20 LUFS, lowered for every copy together if one copy would otherwise exceed -1 dBTP. The page shows the level it used. Equal loudness keeps "louder sounds better" out of the verdict.

**Output folder safety:** `--out` must be new or empty. `--replace` rebuilds only a folder that has `comparison.json`, and it removes only what an earlier build wrote.

## Gotcha when checking the page through a server

Browsers seek audio only when the server answers range requests. `python3 -m http.server` does not, so on it every click jumps back to 0:00. Opened from disk (`xdg-open Compare/index.html`), seeking works.

## Files

| File | Role |
|---|---|
| `command.py` | Arguments and names, `--describe` parsing. |
| `build.py` | `Version`, `build_comparison`: validates, measures, writes copies, draws, writes the folder. |
| `listening.py` | The shared listening level and the 16-bit copies, which refuse to clip. |
| `visuals.py` | 1600 waveform points (min and max per slice) and the momentary loudness curve. |
| `page.py`, `page.html` | The template and how the data is filled into it. |
