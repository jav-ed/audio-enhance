# Architecture: Audio Enhancement Pipeline

The installed CLI detects the media type for a single file and requires explicit audio or video commands for directories. Both media paths discover and preflight a complete batch before loading DeepFilterNet or writing output, then process one file at a time through the same mono float32 pipeline.

## Command and batch flow

1. `src/audio_enhancement/cli.py` accepts a single file with its mode inferred from a supported extension, or an explicit `audio` / `video` subcommand with a file or directory. Exactly one of `--denoise` or `--no-denoise` remains required. A directory without a mode fails before batch processing.
2. `src/audio_enhancement/media/discovery.py` validates the input and scans only immediate directory children. Audio accepts `.wav`; video accepts `.avi`, `.flv`, `.mkv`, `.mov`, `.mp4`, and `.wmv`.
3. `src/audio_enhancement/batch.py` resolves outputs under `1_Edit/` by default and rejects source collisions, duplicate targets, and existing output files before processing starts.
4. `batch.py`'s `build_pipeline` creates one `EnhancementPipeline` for the batch from `--chain` (default `voice`). When denoising is enabled, one DeepFilterNet model is loaded and reused for every file.
5. The selected media adapter reads normalized float32 samples. The pipeline converts stereo to mono, optionally denoises, applies the shared filters, and returns mono float32 samples.
6. The media adapter writes an atomic temporary output and promotes it to the final path only after encoding succeeds.
7. `batch.py` may delete the source only after the finalized output exists and only when `--delete-source` was explicitly supplied.

## Shared audio contract

`src/audio_enhancement/media/audio.py` owns `AudioBuffer`, the boundary shared by all media and DSP code:

- dtype is `float32`;
- values are finite and within `[-1, 1]`;
- shape is `(samples,)` or `(samples, channels)` before mono conversion;
- sample rate is a positive integer;
- empty audio and unsupported channel counts are hard errors.

WAV integer samples are normalized explicitly. Float input above 0 dBFS (float WAV, or a hot AAC track decoded by FFmpeg) is scaled down exactly to full scale by `media/audio.py`'s `fit_float_headroom`: in float that is not clipping, and the gain is lossless and re-targeted by every chain afterwards. Float peaks above +24 dBFS, NaN and infinity remain hard errors, because they point to mis-encoded data. Until 2026-12-04 every float peak above 0 dBFS was rejected, which made hot recordings, video included, unprocessable.

## Enhancement sequence

Both chains start the same way: mono conversion (one channel is flattened, two are averaged, see `media/audio.py`'s `mix_to_mono`), then the chain's own steps. DeepFilterNet, when chosen, resamples to the model rate and back so media timing stays stable.

### Voice chain (default since 2026-12-05)

`voice_chain.py` holds every value with its reason; `pipeline.py` runs its `pre_denoise` step before the denoiser and its filter chain after it.

1. Working level: -23 LUFS, so each threshold below means the same for a quiet or a hot take.
2. Optional DeepFilterNet with attenuation capped at 18 dB, which keeps word endings and breaths.
3. Butterworth high-pass, order 2, 70 Hz: rumble only.
4. Mud cut: 260 Hz, -3 dB, Q 1.1.
5. Compressor: -24 dB threshold, 2.5:1, 10 dB knee, 12 ms attack, 120 ms release.
6. De-esser: 4.5 to 8.5 kHz, -36 dB threshold, 4:1.
7. Presence 3.2 kHz +2.5 dB (Q 0.8) and an air shelf at 10 kHz +2 dB.
8. Delivery: -16 LUFS (`--target-lufs` changes it), then `stages/true_peak.py`'s limiter to -1 dBTP. It detects peaks on the 4x oversampled signal and ramps its gain over 5 ms on each side of an over.

### Classic chain (`--chain classic`, the former default)

1. Optional DeepFilterNet at full strength.
2. Butterworth high-pass filter, order 4, -3 dB at 80 Hz: -24 dB at 40 Hz, flat from about 120 Hz. Until 2026-12-04 this was a Chebyshev type II design whose "80 Hz" was really the stopband edge, cutting the voice up to about 200 Hz; see `Investigation/Voice_Workflow/results.md`.
3. Compressor: -10 dB threshold, 4:1 ratio, 18 dB soft knee, 5 ms attack, 50 ms release.
4. Lookahead limiter: -1 dB threshold, 5 ms lookahead (sample peaks only).
5. Peak normalization: -1 dBFS target.

## Media adapters

### WAV

`media/audio.py` reads signed PCM or floating-point WAV through SciPy and always writes a mono 32-bit float WAV at the processed sample rate. The writer uses an adjacent temporary file plus atomic replacement, and never overwrites an existing target.

### Video

`media/video.py` uses ffprobe to require video and audio stream metadata (channel count included) and MediaInfo to require an explicit CFR or VFR classification. FFmpeg decodes the first audio stream in its native channels; `mix_to_mono` averages them. FFmpeg's own `-ac 1` is not used, because it sums at -3 dB each and made dual-mono camera audio 3 dB hotter (fixed 2026-12-05). FFmpeg copies the first video stream without re-encoding and encodes the enhanced mono track with the source audio codec at 256 kbps; FFmpeg's mono AAC default of about 70 kbps dulled the voice and its overshoot broke the -1 dBTP ceiling. VFR input uses MKV output; CFR input retains its source suffix.

## Module ownership

| Path | Responsibility |
|---|---|
| `cli.py` | Arguments, subcommand routing, user-facing expected errors, and result output. |
| `config.py` | Immutable operator choices. |
| `batch.py` | Batch preflight, pipeline reuse, per-file orchestration, and source deletion. |
| `pipeline.py` | Media-independent enhancement sequence: mono, optional `pre_denoise` step, optional denoiser, filter chain. |
| `voice_chain.py` | The default voice chain: its working level, denoise cap and every stage value with the reason for it. |
| `stages/` | Stages the voice chain is built from: corrective, presence and air EQ, de-esser, LUFS normalization, and the oversampled true-peak limiter. |
| `denoise.py` | Lazy CPU-only DeepFilterNet loading, sample-rate round trips and the optional attenuation cap. |
| `filters.py` | High-pass, compression, limiting, and peak normalization: the classic chain, and the high-pass and compressor the voice chain reuses. |
| `soundcraft.py` | Experimental secondary chain, opt-in only (`--chain soundcraft`); shells out to `soundcraft-cli`. Still under evaluation, see `Project_Manag/Docs/Investigation/`. |
| `experimental/` | The toggleable research chain built from `stages/` (see `Project_Manag/Docs/Investigation/Dsp_Alternatives/experimental_Python_Chain.md`) and `soundcraft_chain.py`, which renders the same stages through soundcraft-cli's plugins for engine comparisons. Neither is a CLI option. |
| `analysis/` | Measurement only, never processing: `audio-enhance analyze` and the goal checks. See [analysis.md](analysis.md). |
| `compare/` | The listening page for several versions (`audio-enhance compare`), built on `analysis/`. See [comparison.md](comparison.md). |
| `media/audio.py` | Normalized buffer contract plus WAV reading (fitted for processing, or level-preserving for analysis) and atomic writing. |
| `media/video.py` | Video probing, audio extraction in native channels, and atomic FFmpeg remuxing. |
| `media/discovery.py` | Supported extensions, non-recursive discovery, and output collision checks. |
| `Experiments/` | Historical metadata, resampling, plotting, and notebook work outside production imports. |
