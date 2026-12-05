# Investigation: Pedalboard DSP Comparison

Measured whether `filters.py`'s hand-rolled compressor, limiter, and peak-normalize are good,
or slow and quietly wrong, by running real speech through both the current chain and a
pure-Python alternative. All numbers below are from real runs, not estimates.

## Why this started

`compress_audio` and `apply_limiter` in `src/audio_enhancement/filters.py` smooth their gain
with a per-sample Python `for` loop, detect level from the instantaneous sample rather than an
RMS window, and use linear gain ramps instead of the exponential attack/release every real
compressor uses. `normalize_peak` targets peak dBFS, not perceived loudness. None of this had
been measured before this investigation; `Project_Manag/Live_Working/open_Issues.md` had
flagged the performance question as open.

## Method

Source: `test.wav` (repo root, 50.9s, mono, real speech recording, pre-dates the new
microphone). Ran it through:

1. The current pipeline (`audio-enhance ... --no-denoise`), isolating the DSP chain from
   DeepFilterNet.
2. A Pedalboard chain (`HighpassFilter(80 Hz)` into `Compressor(threshold=-10dB, ratio=4,
   attack=5ms, release=50ms)` into `Limiter(threshold=-1dB, release=50ms)`), followed by
   `pyloudnorm` normalizing to a -16 LUFS target.

Both installed as throwaway dependencies (`uv run --with pedalboard --with pyloudnorm`), not
yet added to `pyproject.toml`.

## Results

| | Processing time | Peak | Integrated loudness |
|---|---|---|---|
| Current hand-rolled chain | 3.73s for 51s of audio | -1.0 dBFS | -19.9 LUFS |
| Pedalboard + pyloudnorm (-16 LUFS target) | 0.17s for 51s of audio | -2.3 dBFS | -16.0 LUFS |

22.5x faster, and on target for loudness. The current chain hits its peak target but lands
nearly 4 LU quieter than a typical podcast loudness target despite that, because peak
normalization has no relationship to perceived loudness.

An isolated per-stage timing on a separate 1-minute synthetic loop (same source, tiled)
attributed the slowness: high-pass (SciPy, vectorized) cost 0.03s; the compressor's Python
loop cost 1.56s; the limiter's Python loop cost 2.25s; peak normalize cost under 0.01s. The
two hand-written loops are effectively the entire runtime cost.

## Re-run on the real new-microphone recording (2026-10-22)

Repeated the comparison on `5_Amplification_Check.wav` (extracted from the new microphone's
own test footage, see `../Soundcraft/integration.md`), not the old-mic `test.wav`. The raw
extraction clipped slightly (peak 1.0246, +0.21 dBFS over digital zero) and was rejected by
`AudioBuffer`'s hard validation as designed at the time (since 2026-12-04, float input above 0 dBFS is fitted to full scale on read instead; see `Architecture/audio_Pipeline.md`); trimmed by -0.71 dB before anything else so all
four variants below start from the same safe, unclipped source.

Naively loudness-matching all four to -16 LUFS, the same target used in the first comparison,
**clipped the current pipeline's own output at +1.64 dBFS.** Its pre-match peak was already at
its own -1.0 dBFS peak-normalize target, with loudness measuring only -18.64 LUFS: reaching
-16 LUFS needed +2.64 dB of gain, and the peak had no headroom to absorb it. Pedalboard
(-16.00 LUFS pre-match, -2.70 dBFS peak) and the SoundCraft bounce (-16.93 LUFS, -1.00 dBFS
peak) both had real headroom at the same nominal loudness.

Recomputed a shared safe target the way `Scratch/Audio_Comparison/create_Comparison.py`
already does it (not a fixed number): each variant's own `loudness + ceiling - peak` caps how
loud the comparison can go without that variant clipping, and the lowest cap wins. That forced
the whole four-way comparison down to **-19.0 LUFS**, quieter than intended, specifically
because of the current chain's narrow headroom at a given loudness. All four are safe at that
target (peaks from -5.76 to -1.36 dBFS) and were sent for listening.

This is itself a finding, not just a methodology fix: at a fixed loudness, the current
hand-rolled chain has measurably less peak headroom than either alternative, on real
microphone audio, not a synthetic or old-mic test case.

## Listening verdict (2026-10-22, from you directly)

Pedalboard: terrible. Current hand-rolled chain: good. SoundCraft bounce: good. This is the
real answer the whole comparison was built to get, and it overrides the design-quality read
earlier in this file: a textbook-correct compressor design did not sound good here, on real
speech, at the specific settings used (threshold -10dB, ratio 4, attack 5ms, release 50ms,
limiter at -1dB). Pedalboard is dropped from active consideration unless a later pass wants to
retune it specifically and re-test, not resurrect it on the strength of its design alone.

The current chain held up against two serious alternatives on real new-mic audio. That is
itself the headline finding of this investigation so far: whatever its performance and
peak-headroom issues (both still real, see above), its *sound* was not the problem.

## What this does not answer yet

No one has listened to the Pedalboard output against the current output. Both files were
rendered to `Scratch/compare/` (disposable, not kept) during this session; a proper
loudness-matched comparison belongs in the existing harness at
`Scratch/Audio_Comparison/create_Comparison.py`, not a one-off script, so the next pass should
add a Pedalboard variant there instead of re-running this ad hoc test.

## License and dependency notes

Pedalboard (Spotify) is GPLv3 and installs as a prebuilt wheel, no compiler needed. pyloudnorm
is MIT. Neither needs the Rust toolchain that DeepFilterNet's `deepfilterlib` extra needs.
GPLv3 has no practical effect on a tool used only for our own audio, only on redistribution.
