"""Integrated loudness, true peak and loudness range of a mono signal."""

from __future__ import annotations

import numpy as np
import pyloudnorm as pyln
from pyloudnorm.iirfilter import IIRfilter

from audio_enhancement.analysis.source import Signal
from audio_enhancement.errors import EnhancementError
from audio_enhancement.stages.true_peak import true_peak_db


# EBU Tech 3342: 3 s short-term windows; 1 s hop is enough for a speech recording.
_SHORT_TERM_SECONDS = 3.0
_HOP_SECONDS = 1.0
_ABSOLUTE_GATE_LUFS = -70.0
_RELATIVE_GATE_LU = -20.0


def integrated_lufs(samples: Signal, sample_rate: int) -> float:
    """ITU-R BS.1770 integrated loudness."""

    try:
        value = float(pyln.Meter(sample_rate).integrated_loudness(samples))
    except ValueError as error:
        raise EnhancementError(f"Could not measure integrated loudness: {error}") from error
    if not np.isfinite(value):
        raise EnhancementError(
            "Could not measure integrated loudness: the signal is silent or too short "
            "for BS.1770 gating."
        )
    return value


def true_peak_dbtp(samples: Signal) -> float:
    """Peak of the 4x oversampled signal, which catches overs between samples."""

    return true_peak_db(samples)


def loudness_range_lu(samples: Signal, sample_rate: int) -> float:
    """LRA-style spread: 95th minus 10th percentile of gated short-term loudness."""

    window = int(_SHORT_TERM_SECONDS * sample_rate)
    hop = int(_HOP_SECONDS * sample_rate)
    if len(samples) < window + 2 * hop:
        raise EnhancementError(
            f"Could not measure loudness range: needs at least "
            f"{_SHORT_TERM_SECONDS + 2 * _HOP_SECONDS:.0f} s of audio, got "
            f"{len(samples) / sample_rate:.1f} s."
        )

    weighted = k_weighted(samples, sample_rate)
    short_term = np.array([
        -0.691 + 10.0 * np.log10(np.mean(weighted[start:start + window] ** 2) + 1e-20)
        for start in range(0, len(weighted) - window + 1, hop)
    ])
    gated = short_term[short_term > _ABSOLUTE_GATE_LUFS]
    if gated.size == 0:
        raise EnhancementError("Could not measure loudness range: every window is below -70 LUFS.")
    relative_gate = 10.0 * np.log10(np.mean(10.0 ** (gated / 10.0))) + _RELATIVE_GATE_LU
    gated = gated[gated > relative_gate]
    return float(np.percentile(gated, 95) - np.percentile(gated, 10))


def k_weighted(samples: Signal, sample_rate: int) -> Signal:
    # The two BS.1770 K-weighting stages, built the way pyloudnorm's Meter builds them;
    # constructed here because the Meter keeps its filters private.
    shelf = IIRfilter(4.0, 1.0 / np.sqrt(2.0), 1500.0, sample_rate, "high_shelf")
    high_pass = IIRfilter(0.0, 0.5, 38.0, sample_rate, "high_pass")
    return high_pass.apply_filter(shelf.apply_filter(samples))
