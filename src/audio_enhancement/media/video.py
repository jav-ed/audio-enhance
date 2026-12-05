"""Video audio extraction, metadata validation, and FFmpeg remuxing."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any

import numpy as np

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.audio import AudioBuffer, FloatAudio, fit_float_headroom, mix_to_mono


@dataclass(frozen=True, slots=True)
class VideoContext:
    source_path: Path
    audio_codec: str
    sample_rate: int
    frame_rate_mode: str
    channels: int
    # The enhanced track is encoded at this rate: the source's own quality, never
    # more (a bigger file without a better sound) and never less.
    audio_bit_rate: int

    @property
    def output_suffix(self) -> str:
        return ".mkv" if self.frame_rate_mode == "VFR" else self.source_path.suffix.lower()


def probe_video(path: Path) -> VideoContext:
    _require_command("ffprobe")
    _require_command("mediainfo")

    probe = _run_json_command(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "stream=codec_type,codec_name,sample_rate,channels,bit_rate",
            "-of",
            "json",
            str(path),
        ],
        purpose=f"probing streams in '{path}'",
    )
    streams = probe.get("streams")
    if not isinstance(streams, list):
        raise EnhancementError(f"ffprobe returned no stream list for '{path}'.")

    video_stream = next(
        (stream for stream in streams if stream.get("codec_type") == "video"),
        None,
    )
    audio_stream = next(
        (stream for stream in streams if stream.get("codec_type") == "audio"),
        None,
    )
    if video_stream is None:
        raise EnhancementError(f"No video stream found in '{path}'.")
    if audio_stream is None:
        raise EnhancementError(f"No audio stream found in '{path}'.")

    codec = audio_stream.get("codec_name")
    raw_sample_rate = audio_stream.get("sample_rate")
    if not isinstance(codec, str) or not codec:
        raise EnhancementError(f"Audio codec is missing from ffprobe output for '{path}'.")
    try:
        sample_rate = int(raw_sample_rate)
    except (TypeError, ValueError) as error:
        raise EnhancementError(
            f"Audio sample rate is missing or malformed for '{path}': {raw_sample_rate!r}."
        ) from error
    if sample_rate <= 0:
        raise EnhancementError(f"Audio sample rate must be positive for '{path}': {sample_rate}.")

    channels = audio_stream.get("channels")
    if not isinstance(channels, int) or channels <= 0:
        raise EnhancementError(f"Audio channel count is missing or malformed for '{path}': {channels!r}.")

    frame_rate_mode = _read_frame_rate_mode(path)
    bit_rate = _audio_bit_rate(path, audio_stream.get("bit_rate"))
    return VideoContext(path, codec, sample_rate, frame_rate_mode, channels, bit_rate)


def _audio_bit_rate(path: Path, reported: Any) -> int:
    # MP4 and MOV report the stream's bit rate; MKV usually does not, so there it is
    # measured: the audio packets' bytes over the stream's duration.
    if reported is not None:
        try:
            return int(reported)
        except (TypeError, ValueError) as error:
            raise EnhancementError(f"Audio bit rate is malformed for '{path}': {reported!r}.") from error

    probe = _run_json_command(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
         "packet=size,pts_time,duration_time", "-of", "json", str(path)],
        purpose=f"measuring the audio bit rate of '{path}'",
    )
    packets = probe.get("packets")
    if not isinstance(packets, list) or not packets:
        raise EnhancementError(f"ffprobe found no audio packets to measure the bit rate of '{path}'.")
    try:
        total_bytes = sum(int(packet["size"]) for packet in packets)
        start = float(packets[0]["pts_time"])
        end = float(packets[-1]["pts_time"]) + float(packets[-1]["duration_time"])
    except (KeyError, TypeError, ValueError) as error:
        raise EnhancementError(f"ffprobe returned malformed audio packets for '{path}': {error}") from error
    if end <= start:
        raise EnhancementError(f"Audio stream of '{path}' has no duration to measure a bit rate over.")
    return round(total_bytes * 8 / (end - start))


def read_video_audio(context: VideoContext) -> AudioBuffer:
    # Hot AAC decodes to float above 1.0; fit it like a float WAV.
    samples = read_video_audio_level_preserving(context)
    return AudioBuffer(fit_float_headroom(samples, context.source_path), context.sample_rate)


def read_video_audio_level_preserving(context: VideoContext) -> FloatAudio:
    """Decode the first audio stream to mono float32 at its decoded level (may exceed 1.0)."""

    _require_command("ffmpeg")
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(context.source_path),
        "-map",
        "0:a:0",
        "-f",
        "f32le",
        "-ar",
        str(context.sample_rate),
        "pipe:1",
    ]
    # No -ac: FFmpeg's own channel conversion is not level-preserving (stereo to
    # mono +3 dB, mono to stereo -3 dB). Decode the native layout and average here.
    result = subprocess.run(command, capture_output=True, check=False)
    if result.returncode != 0:
        details = result.stderr.decode(errors="replace").strip()
        raise EnhancementError(
            f"FFmpeg could not extract audio from '{context.source_path}': {details}"
        )
    if not result.stdout:
        raise EnhancementError(f"FFmpeg extracted no audio samples from '{context.source_path}'.")
    if len(result.stdout) % np.dtype("<f4").itemsize != 0:
        raise EnhancementError(
            f"FFmpeg returned malformed float32 audio for '{context.source_path}': "
            f"{len(result.stdout)} bytes."
        )

    # FFmpeg owns codec/channel decoding. The shared pipeline receives the same
    # normalized mono float contract as WAV input and remains media-independent.
    samples = np.frombuffer(result.stdout, dtype="<f4").copy()
    if samples.size % context.channels != 0:
        raise EnhancementError(
            f"FFmpeg returned {samples.size} samples for '{context.source_path}', "
            f"not a whole number of {context.channels}-channel frames."
        )
    frames = samples.reshape(-1, context.channels)
    return mix_to_mono(frames, str(context.source_path))


def write_video(path: Path, context: VideoContext, audio: AudioBuffer) -> None:
    _require_command("ffmpeg")
    if audio.samples.ndim != 1:
        raise EnhancementError(
            f"Enhanced video audio must be mono, got shape {audio.samples.shape}."
        )
    if path.suffix.lower() != context.output_suffix:
        raise EnhancementError(
            f"Video output suffix must be '{context.output_suffix}' for '{context.source_path}', "
            f"got '{path.suffix}'."
        )
    if path.exists():
        raise EnhancementError(
            f"Refusing to overwrite existing output '{path}'. Choose another output directory."
        )

    path.parent.mkdir(parents=True, exist_ok=True)
    handle = tempfile.NamedTemporaryFile(
        dir=path.parent,
        prefix=f".{path.stem}.",
        suffix=path.suffix,
        delete=False,
    )
    temporary_path = Path(handle.name)
    handle.close()
    temporary_path.unlink()

    command = [
        "ffmpeg",
        "-v",
        "error",
        "-i",
        str(context.source_path),
        "-f",
        "f32le",
        "-ar",
        str(audio.sample_rate),
        "-ac",
        "1",
        "-i",
        "pipe:0",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-map_metadata",
        "0",
        "-c:v",
        "copy",
        "-c:a",
        context.audio_codec,
        # The source's own rate. FFmpeg's AAC default for mono is about 70 kbps: it
        # dulls the voice and its overshoot lifted a -1.0 dBTP chain output to
        # -0.25 dBTP. At 192 kbps and up the overshoot measured 0.01 dB (2026-12-05).
        "-b:a",
        str(context.audio_bit_rate),
        "-ac",
        "1",
        "-channel_layout",
        "mono",
        "-metadata:s:a:0",
        "title=Enhanced Audio",
        str(temporary_path),
    ]
    result = subprocess.run(
        command,
        input=audio.samples.astype("<f4", copy=False).tobytes(),
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        temporary_path.unlink(missing_ok=True)
        details = result.stderr.decode(errors="replace").strip()
        raise EnhancementError(
            f"FFmpeg could not write enhanced video '{path}': {details}"
        )

    try:
        # The source is eligible for deletion only after this atomic promotion.
        os.replace(temporary_path, path)
    except OSError as error:
        temporary_path.unlink(missing_ok=True)
        raise EnhancementError(f"Could not finalize enhanced video '{path}': {error}") from error


def _read_frame_rate_mode(path: Path) -> str:
    metadata = _run_json_command(
        ["mediainfo", "--Output=JSON", str(path)],
        purpose=f"reading frame-rate mode from '{path}'",
    )
    media = metadata.get("media")
    tracks = media.get("track") if isinstance(media, dict) else None
    if not isinstance(tracks, list):
        raise EnhancementError(f"MediaInfo returned no track list for '{path}'.")

    video_track = next((track for track in tracks if track.get("@type") == "Video"), None)
    if video_track is None:
        raise EnhancementError(f"MediaInfo returned no video track for '{path}'.")

    mode = video_track.get("FrameRate_Mode")
    if mode not in {"CFR", "VFR"}:
        raise EnhancementError(
            f"Unsupported or missing frame-rate mode for '{path}': {mode!r}. "
            "Expected MediaInfo to report CFR or VFR."
        )
    return str(mode)


def _run_json_command(command: list[str], purpose: str) -> dict[str, Any]:
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise EnhancementError(
            f"Command failed while {purpose}: {result.stderr.strip()}"
        )

    try:
        parsed = json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise EnhancementError(
            f"Command returned malformed JSON while {purpose}: {error}"
        ) from error
    if not isinstance(parsed, dict):
        raise EnhancementError(f"Command returned non-object JSON while {purpose}.")
    return parsed


def _require_command(command: str) -> None:
    if shutil.which(command) is None:
        raise EnhancementError(
            f"Required system command '{command}' was not found on PATH. "
            "Install FFmpeg and MediaInfo before processing videos."
        )
