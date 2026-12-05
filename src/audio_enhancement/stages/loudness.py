"""Loudness-target (LUFS) normalization, the alternative to filters.normalize_peak.

Peak-normalize can never exceed its target by construction (it rescales to exactly
hit the target peak); a LUFS gain change has no such guarantee, so callers must run
a limiter again after this, not just before it (voice_chain.py uses stages/true_peak.py).
"""

from __future__ import annotations

import numpy as np
import pyloudnorm as pyln

from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import FloatWorkingAudio


def normalize_loudness(
    samples: FloatWorkingAudio,
    sample_rate: int,
    target_lufs: float,
) -> FloatWorkingAudio:
    """Scale samples so their ITU-R BS.1770 integrated loudness hits target_lufs."""

    meter = pyln.Meter(sample_rate)
    try:
        current_lufs = meter.integrated_loudness(samples)
    except ValueError as error:
        raise EnhancementError(f"Could not measure loudness: {error}") from error

    if not np.isfinite(current_lufs):
        raise EnhancementError(
            f"Could not measure loudness (meter returned {current_lufs}); audio is "
            "likely silent or too short for a reliable BS.1770 gating measurement."
        )

    gain_db = target_lufs - current_lufs
    return samples * (10.0 ** (gain_db / 20.0))
