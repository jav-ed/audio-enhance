"""Optional corrective and creative EQ stages, built on the RBJ Audio EQ Cookbook
biquad formulas (peaking/bell and high-shelf). Each public function is a single
shaped band; apply_filter_chain's chain stays untouched, these are only used by
experimental.py's opt-in chain.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import sosfilt

from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import FloatWorkingAudio


def mud_cut_eq(
    samples: FloatWorkingAudio,
    sample_rate: int,
    frequency_hz: float = 300.0,
    gain_db: float = -3.0,
    q: float = 1.0,
) -> FloatWorkingAudio:
    """Narrow cut in the boxy/muddy range, corrective, applied before compression."""

    sos = _peaking_sos(frequency_hz, q, gain_db, sample_rate)
    return np.asarray(sosfilt(sos, samples), dtype=np.float64)


def presence_eq(
    samples: FloatWorkingAudio,
    sample_rate: int,
    frequency_hz: float = 2500.0,
    gain_db: float = 1.5,
    q: float = 1.0,
) -> FloatWorkingAudio:
    """Gentle clarity boost. 2.5 kHz sits in the male-voice presence range, lower
    than the 3-5 kHz commonly used for higher voices.
    """

    sos = _peaking_sos(frequency_hz, q, gain_db, sample_rate)
    return np.asarray(sosfilt(sos, samples), dtype=np.float64)


def air_shelf_eq(
    samples: FloatWorkingAudio,
    sample_rate: int,
    frequency_hz: float = 9500.0,
    gain_db: float = 2.0,
    slope: float = 1.0,
) -> FloatWorkingAudio:
    """Gentle high-shelf for openness. Apply after de-essing: boosting air before
    de-essing re-exposes sibilance the de-esser already tamed.
    """

    sos = _high_shelf_sos(frequency_hz, slope, gain_db, sample_rate)
    return np.asarray(sosfilt(sos, samples), dtype=np.float64)


def _peaking_sos(frequency_hz: float, q: float, gain_db: float, sample_rate: int) -> np.ndarray:
    """RBJ cookbook peaking (bell) EQ, as a single second-order section."""

    if not 0.0 < frequency_hz < 0.5 * sample_rate:
        raise EnhancementError(f"EQ frequency {frequency_hz} Hz is invalid for sample rate {sample_rate} Hz.")
    if q <= 0.0:
        raise EnhancementError(f"EQ Q must be positive, got {q}.")

    a = 10.0 ** (gain_db / 40.0)
    omega = 2.0 * np.pi * frequency_hz / sample_rate
    cos_omega, sin_omega = np.cos(omega), np.sin(omega)
    alpha = sin_omega / (2.0 * q)

    b0 = 1.0 + alpha * a
    b1 = -2.0 * cos_omega
    b2 = 1.0 - alpha * a
    a0 = 1.0 + alpha / a
    a1 = -2.0 * cos_omega
    a2 = 1.0 - alpha / a
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])


def _high_shelf_sos(frequency_hz: float, slope: float, gain_db: float, sample_rate: int) -> np.ndarray:
    """RBJ cookbook high-shelf EQ, as a single second-order section."""

    if not 0.0 < frequency_hz < 0.5 * sample_rate:
        raise EnhancementError(f"EQ frequency {frequency_hz} Hz is invalid for sample rate {sample_rate} Hz.")
    if slope <= 0.0:
        raise EnhancementError(f"EQ shelf slope must be positive, got {slope}.")

    a = 10.0 ** (gain_db / 40.0)
    omega = 2.0 * np.pi * frequency_hz / sample_rate
    cos_omega, sin_omega = np.cos(omega), np.sin(omega)
    alpha = sin_omega / 2.0 * np.sqrt((a + 1.0 / a) * (1.0 / slope - 1.0) + 2.0)
    two_sqrt_a_alpha = 2.0 * np.sqrt(a) * alpha

    b0 = a * ((a + 1.0) + (a - 1.0) * cos_omega + two_sqrt_a_alpha)
    b1 = -2.0 * a * ((a - 1.0) + (a + 1.0) * cos_omega)
    b2 = a * ((a + 1.0) + (a - 1.0) * cos_omega - two_sqrt_a_alpha)
    a0 = (a + 1.0) - (a - 1.0) * cos_omega + two_sqrt_a_alpha
    a1 = 2.0 * ((a - 1.0) - (a + 1.0) * cos_omega)
    a2 = (a + 1.0) - (a - 1.0) * cos_omega - two_sqrt_a_alpha
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]])
