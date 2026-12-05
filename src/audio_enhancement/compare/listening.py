"""Loudness-matched listening copies: equal loudness keeps "louder sounds better" out of the verdict."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.io import wavfile

from audio_enhancement.analysis.report import Measurement
from audio_enhancement.analysis.source import Signal
from audio_enhancement.errors import EnhancementError


LISTEN_LUFS = -20.0
# Copies keep this true-peak headroom, so no copy clips in the browser's decoder.
LISTEN_CEILING_DBTP = -1.0


def matched_level_lufs(measurements: list[Measurement]) -> float:
    """The one level every copy plays at: -20 LUFS, lower only if a copy would exceed -1 dBTP.

    All copies share it, so the comparison stays fair; the page shows the level used.
    """

    fits = [m.lufs + (LISTEN_CEILING_DBTP - m.true_peak_dbtp) for m in measurements]
    return min(LISTEN_LUFS, *fits)


def matched_copy(samples: Signal, measurement: Measurement, level_lufs: float) -> Signal:
    return samples * 10.0 ** ((level_lufs - measurement.lufs) / 20.0)


def write_pcm16(path: Path, samples: Signal, sample_rate: int) -> None:
    # 16-bit PCM plays in every browser; the copies are for listening, not for delivery.
    peak = float(np.max(np.abs(samples)))
    if peak > 1.0:
        raise EnhancementError(
            f"Listening copy '{path.name}' would clip (peak {peak:.3f}); the matched level is wrong."
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(path, sample_rate, np.round(samples * 32767.0).astype(np.int16))
