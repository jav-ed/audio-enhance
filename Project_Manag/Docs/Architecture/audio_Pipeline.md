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

WAV integer samples are normalized explicitly. Float WAV values above 0 dBFS are rejected with a descriptive error rather than silently scaled.

## Enhancement sequence

1. Mono conversion: one-channel input is flattened; stereo input is averaged.
2. Optional DeepFilterNet: input is resampled to the model rate when necessary, enhanced, then resampled back to the original rate so media timing stays stable.
3. Chebyshev Type II high-pass filter: 80 Hz cutoff, order 5, 60 dB stop-band attenuation.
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
| `filters.py` | High-pass, compression, limiting, and peak normalization. |
| `media/audio.py` | Normalized buffer contract plus WAV reading and atomic writing. |
| `media/video.py` | Video probing, audio extraction, and atomic FFmpeg remuxing. |
| `media/discovery.py` | Supported extensions, non-recursive discovery, and output collision checks. |
| `Experiments/` | Historical metadata, resampling, plotting, and notebook work outside production imports. |
