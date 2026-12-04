# Architecture: Audio Enhancement Pipeline

The installed CLI detects the media type for a single file and requires explicit audio or video commands for directories. Both media paths discover and preflight a complete batch before loading DeepFilterNet or writing output, then process one file at a time through the same mono float32 pipeline.

## Command and batch flow

1. `src/audio_enhancement/cli.py` accepts a single file with its mode inferred from a supported extension, or an explicit `audio` / `video` subcommand with a file or directory. Exactly one of `--denoise` or `--no-denoise` remains required. A directory without a mode fails before batch processing.
2. `src/audio_enhancement/media/discovery.py` validates the input and scans only immediate directory children. Audio accepts `.wav`; video accepts `.avi`, `.flv`, `.mkv`, `.mov`, `.mp4`, and `.wmv`.
3. `src/audio_enhancement/batch.py` resolves outputs under `1_Edit/` by default and rejects source collisions, duplicate targets, and existing output files before processing starts.
4. One `EnhancementPipeline` is created for the batch. When denoising is enabled, one DeepFilterNet model is loaded and reused for every file.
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

1. Mono conversion: one-channel input is flattened; stereo input is averaged.
2. Optional DeepFilterNet: input is resampled to the model rate when necessary, enhanced, then resampled back to the original rate so media timing stays stable.
3. Butterworth high-pass filter, order 4, -3 dB at 80 Hz: -24 dB at 40 Hz, flat from about 120 Hz. Until 2026-12-04 this was a Chebyshev type II design whose "80 Hz" was really the stopband edge, cutting the voice up to about 200 Hz; see `Investigation/Voice_Workflow/results.md`.
4. Compressor: -10 dB threshold, 4:1 ratio, 18 dB soft knee, 5 ms attack, 50 ms release.
5. Lookahead limiter: -1 dB threshold, 5 ms lookahead.
6. Peak normalization: -1 dBFS target.

## Media adapters

### WAV

`media/audio.py` reads signed PCM or floating-point WAV through SciPy and always writes a mono 32-bit float WAV at the processed sample rate. The writer uses an adjacent temporary file plus atomic replacement, and never overwrites an existing target.

### Video

`media/video.py` uses FFmpeg to extract the first audio stream as mono float32, ffprobe to require video and audio stream metadata, and MediaInfo to require an explicit CFR or VFR classification. FFmpeg copies the first video stream without re-encoding and encodes the enhanced mono track with the source audio codec. VFR input uses MKV output; CFR input retains its source suffix.

## Module ownership

| Path | Responsibility |
|---|---|
| `cli.py` | Arguments, subcommand routing, user-facing expected errors, and result output. |
| `config.py` | Immutable operator choices. |
| `batch.py` | Batch preflight, pipeline reuse, per-file orchestration, and source deletion. |
| `pipeline.py` | Media-independent enhancement sequence. |
| `denoise.py` | Lazy CPU-only DeepFilterNet loading and sample-rate round trips. |
| `filters.py` | High-pass, compression, limiting, and peak normalization: the default chain. |
| `soundcraft.py` | Experimental secondary chain, opt-in only (`--filter-backend soundcraft`); shells out to `soundcraft-cli`. Still under evaluation, see `Project_Manag/Docs/Investigation/`. |
| `experimental/` | Six individually toggleable stages (corrective/presence/air EQ, de-esser, gentle compressor, LUFS normalize) layered onto `filters.py`'s building blocks. Not wired into the CLI yet; see `Project_Manag/Docs/Investigation/experimental_Python_Chain.md`. `soundcraft_chain.py` renders the same six stages through soundcraft-cli's plugins instead, for a one-off engine comparison only. |
| `analysis/` | Measurement only, never processing: `audio-enhance analyze` and the goal checks. See [analysis.md](analysis.md). |
| `media/audio.py` | Normalized buffer contract plus WAV reading (fitted for processing, or level-preserving for analysis) and atomic writing. |
| `media/video.py` | Video probing, audio extraction, and atomic FFmpeg remuxing. |
| `media/discovery.py` | Supported extensions, non-recursive discovery, and output collision checks. |
| `Experiments/` | Historical metadata, resampling, plotting, and notebook work outside production imports. |
