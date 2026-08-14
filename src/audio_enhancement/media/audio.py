"""Normalized audio-buffer contract and strict WAV input/output."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import tempfile
import warnings

import numpy as np
from numpy.typing import NDArray
from scipy.io import wavfile
from scipy.io.wavfile import WavFileWarning

from audio_enhancement.errors import EnhancementError


FloatAudio = NDArray[np.float32]


@dataclass(frozen=True, slots=True)
class AudioBuffer:
    """Audio samples normalized to float32 in the closed range [-1, 1]."""

    samples: FloatAudio
    sample_rate: int

    def __post_init__(self) -> None:
        if not isinstance(self.samples, np.ndarray):
            raise EnhancementError(
                f"Audio samples must be a NumPy array, got {type(self.samples).__name__}."
            )
        if self.samples.dtype != np.float32:
            raise EnhancementError(
                f"Audio samples must use float32, got {self.samples.dtype}."
            )
        if self.samples.ndim not in (1, 2):
            raise EnhancementError(
                "Audio samples must have shape (samples,) or (samples, channels); "
                f"got {self.samples.shape}."
            )
        if self.samples.size == 0:
            raise EnhancementError("Audio contains no samples.")
        if self.sample_rate <= 0:
            raise EnhancementError(
                f"Audio sample rate must be positive, got {self.sample_rate}."
            )
        if not np.isfinite(self.samples).all():
            raise EnhancementError("Audio contains NaN or infinite sample values.")

        peak = float(np.max(np.abs(self.samples)))
        if peak > 1.0 + np.finfo(np.float32).eps:
            raise EnhancementError(
                "Audio peak exceeds the normalized [-1, 1] range "
                f"(observed {peak:.6f}). Reduce peaks below 0 dBFS before export."
            )

    def to_mono(self) -> AudioBuffer:
        if self.samples.ndim == 1:
            return self

        channel_count = self.samples.shape[1]
        if channel_count == 1:
            mono = self.samples[:, 0]
        elif channel_count == 2:
            mono = np.mean(self.samples, axis=1, dtype=np.float32)
        else:
            raise EnhancementError(
                "Only mono and stereo inputs are supported; "
                f"received {channel_count} channels."
            )

        return AudioBuffer(np.ascontiguousarray(mono, dtype=np.float32), self.sample_rate)


def read_wav(path: Path) -> AudioBuffer:
    if path.suffix.lower() != ".wav":
        raise EnhancementError(f"Audio input must be a WAV file: {path}")

    try:
        # Audacity may add non-audio metadata chunks that SciPy does not decode.
        # Ignore only that exact warning; sample or container failures still raise.
        with warnings.catch_warnings():
            warnings.filterwarnings(
                "ignore",
                message=r"Chunk \(non-data\) not understood, skipping it\.",
                category=WavFileWarning,
            )
            sample_rate, source_samples = wavfile.read(path)
    except (OSError, ValueError) as error:
        raise EnhancementError(f"Could not read WAV file '{path}': {error}") from error

    samples = _normalize_samples(source_samples, path)
    return AudioBuffer(samples, int(sample_rate))


def write_wav(path: Path, audio: AudioBuffer) -> None:
    if path.suffix.lower() != ".wav":
        raise EnhancementError(f"Audio output must use the .wav extension: {path}")
    if audio.samples.ndim != 1:
        raise EnhancementError(
            f"Enhanced WAV output must be mono, got shape {audio.samples.shape}."
        )
    if path.exists():
        raise EnhancementError(
            f"Refusing to overwrite existing output '{path}'. Choose another output directory."
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    # Write beside the destination and replace atomically so a failed encode never
    # leaves a file that looks complete to the next batch run.
    handle = tempfile.NamedTemporaryFile(
        dir=path.parent,
        prefix=f".{path.stem}.",
        suffix=".wav",
        delete=False,
    )
    temporary_path = Path(handle.name)
    handle.close()

    try:
        wavfile.write(temporary_path, audio.sample_rate, audio.samples)
        os.replace(temporary_path, path)
    except (OSError, ValueError) as error:
        temporary_path.unlink(missing_ok=True)
        raise EnhancementError(f"Could not write WAV file '{path}': {error}") from error


def _normalize_samples(samples: np.ndarray, path: Path) -> FloatAudio:
    if np.issubdtype(samples.dtype, np.signedinteger):
        limits = np.iinfo(samples.dtype)
        scale = float(max(abs(limits.min), abs(limits.max)))
        normalized = samples.astype(np.float32) / scale
    elif np.issubdtype(samples.dtype, np.floating):
        normalized = samples.astype(np.float32)
    else:
        raise EnhancementError(
            f"Unsupported WAV sample encoding in '{path}': {samples.dtype}. "
            "Export signed PCM or 32-bit float WAV from Audacity."
        )

    return np.ascontiguousarray(normalized, dtype=np.float32)
