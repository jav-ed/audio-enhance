"""Load a WAV or video file as the mono signal the pipeline would process, at its real level."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.audio import (
    mix_to_mono,
    read_wav_level_preserving,
    require_plausible_float_peak,
)
from audio_enhancement.media.discovery import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS
from audio_enhancement.media.video import probe_video, read_video_audio_level_preserving


Signal = NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class AnalysisSignal:
    """Mono float64 samples, NOT fitted to [-1, 1]: a hot recording keeps its overs."""

    path: Path
    samples: Signal
    sample_rate: int


def load_signal(path: Path) -> AnalysisSignal:
    resolved = path.expanduser().resolve()
    if not resolved.is_file():
        raise EnhancementError(f"Analysis input is not an existing file: '{resolved}'.")

    suffix = resolved.suffix.lower()
    if suffix in AUDIO_EXTENSIONS:
        samples, sample_rate = read_wav_level_preserving(resolved)
        mono = mix_to_mono(samples, str(resolved))
    elif suffix in VIDEO_EXTENSIONS:
        context = probe_video(resolved)
        mono = read_video_audio_level_preserving(context)
        sample_rate = context.sample_rate
    else:
        accepted = ", ".join(sorted(AUDIO_EXTENSIONS | VIDEO_EXTENSIONS))
        raise EnhancementError(
            f"Cannot analyze '{resolved}': unsupported extension. Accepted: {accepted}."
        )

    require_plausible_float_peak(mono, resolved)
    if mono.size == 0:
        raise EnhancementError(f"Analysis input '{resolved}' contains no samples.")
    return AnalysisSignal(resolved, mono.astype(np.float64), sample_rate)
