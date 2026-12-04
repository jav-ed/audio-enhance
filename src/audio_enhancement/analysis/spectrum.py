"""Tonal balance of speech: named bands relative to the core of the voice."""

from __future__ import annotations

import numpy as np
from scipy.signal import stft

from audio_enhancement.analysis.source import Signal
from audio_enhancement.errors import EnhancementError


# The goal's bands (goal.md). Each is reported relative to CORE_BAND, so a level
# change of the whole file does not move them; only a change of tone does.
CORE_BAND = (300.0, 1200.0)
BANDS: dict[str, tuple[float, float]] = {
    "body": (80.0, 300.0),
    "presence": (2000.0, 5000.0),
    "sibilance": (5000.0, 8000.0),
    "air": (8000.0, 12000.0),
}
# Frames above this energy percentile count as speech; pauses would skew the balance.
_SPEECH_PERCENTILE = 60.0
_FFT_SIZE = 4096


def band_balance_db(samples: Signal, sample_rate: int) -> dict[str, float]:
    highest = max(high for _, high in BANDS.values())
    if sample_rate / 2.0 < highest:
        raise EnhancementError(
            f"Could not measure tonal balance: {sample_rate} Hz audio has no content up to "
            f"{highest:.0f} Hz (the air band). Use at least {int(2 * highest)} Hz."
        )
    if len(samples) < 4 * _FFT_SIZE:
        raise EnhancementError(
            f"Could not measure tonal balance: {len(samples)} samples is too short."
        )

    frequencies, _, spectrum = stft(samples, sample_rate, nperseg=_FFT_SIZE)
    power = np.abs(spectrum) ** 2
    frame_db = 10.0 * np.log10(power.sum(axis=0) + 1e-20)
    speech = power[:, frame_db > np.percentile(frame_db, _SPEECH_PERCENTILE)].mean(axis=1)

    def band_db(low: float, high: float) -> float:
        return float(10.0 * np.log10(speech[(frequencies >= low) & (frequencies < high)].sum() + 1e-20))

    core = band_db(*CORE_BAND)
    return {name: band_db(low, high) - core for name, (low, high) in BANDS.items()}
