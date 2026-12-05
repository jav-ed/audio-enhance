"""Waveform envelope and loudness over time, reduced to a fixed number of points for drawing."""

from __future__ import annotations

import numpy as np

from audio_enhancement.analysis.loudness import k_weighted
from audio_enhancement.analysis.source import Signal
from audio_enhancement.errors import EnhancementError


# One point per horizontal pixel of a wide screen; the page scales it to its width.
POINTS = 1600
# Momentary loudness (EBU R128): fast enough to show single words and the pauses between them.
_MOMENTARY_SECONDS = 0.4
_FLOOR_LUFS = -70.0


def waveform_envelope(samples: Signal, points: int = POINTS) -> tuple[list[float], list[float]]:
    """Lowest and highest sample in each of `points` equal slices of the signal."""

    edges = _slice_edges(len(samples), points)
    lows = np.minimum.reduceat(samples, edges[:-1])
    highs = np.maximum.reduceat(samples, edges[:-1])
    return np.round(lows, 4).tolist(), np.round(highs, 4).tolist()


def loudness_curve(samples: Signal, sample_rate: int, points: int = POINTS) -> list[float]:
    """Momentary loudness in LUFS at the centre of each slice, floored at -70 LUFS."""

    edges = _slice_edges(len(samples), points)
    power = k_weighted(samples, sample_rate) ** 2
    # A running sum makes each 400 ms window mean O(1) instead of re-summing per point.
    running = np.concatenate([[0.0], np.cumsum(power)])
    centres = (edges[:-1] + edges[1:]) // 2
    half = int(_MOMENTARY_SECONDS * sample_rate) // 2
    starts = np.clip(centres - half, 0, len(samples))
    ends = np.clip(centres + half, 0, len(samples))
    mean_power = (running[ends] - running[starts]) / np.maximum(ends - starts, 1)
    lufs = -0.691 + 10.0 * np.log10(mean_power + 1e-20)
    return np.round(np.maximum(lufs, _FLOOR_LUFS), 1).tolist()


def _slice_edges(length: int, points: int) -> np.ndarray:
    if length < points:
        raise EnhancementError(
            f"Cannot draw {points} waveform points from {length} samples; the file is too short."
        )
    return np.linspace(0, length, points + 1).astype(np.int64)
