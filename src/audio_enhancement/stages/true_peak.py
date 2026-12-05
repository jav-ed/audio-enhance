"""True peak: oversampled peak detection and a limiter that holds a true-peak ceiling.

filters.apply_limiter only sees sample peaks, so after it the waveform between samples
still overshoots (the 2026-12-04 chains measured +0.4 and +0.9 dBTP). This one detects
on the 4x oversampled signal, the measure ITU-R BS.1770 true peak uses.
"""

from __future__ import annotations

import numpy as np
from numpy.typing import NDArray
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import resample_poly

from audio_enhancement.errors import EnhancementError


Working = NDArray[np.float64]

_OVERSAMPLE = 4
# Chunked so a long video never needs 4x its samples in memory at once.
_CHUNK_SAMPLES = 1 << 18
# Base-rate samples of real context on each side of a chunk, wider than the
# resampling filter, so chunk edges measure exactly like one long pass.
_CHUNK_PAD = 64
# Gain changes can create a small new overshoot; a few passes settle it.
_MAX_PASSES = 4
_SAFETY_DB = 0.02


def oversampled_peaks(samples: Working) -> Working:
    """For each sample, the largest absolute value among its 4 oversampled points."""

    peaks = np.empty(len(samples), dtype=np.float64)
    for start in range(0, len(samples), _CHUNK_SAMPLES):
        end = min(len(samples), start + _CHUNK_SAMPLES)
        low, high = max(0, start - _CHUNK_PAD), min(len(samples), end + _CHUNK_PAD)
        upsampled = np.abs(resample_poly(samples[low:high], _OVERSAMPLE, 1))
        offset = (start - low) * _OVERSAMPLE
        block = upsampled[offset:offset + (end - start) * _OVERSAMPLE]
        peaks[start:end] = block.reshape(-1, _OVERSAMPLE).max(axis=1)
    return peaks


def true_peak_db(samples: Working) -> float:
    peak = float(np.max(oversampled_peaks(samples)))
    if peak == 0.0:
        raise EnhancementError("Could not measure true peak: the signal is digital silence.")
    return 20.0 * np.log10(peak)


def true_peak_limit(
    samples: Working,
    sample_rate: int,
    ceiling_dbtp: float,
    hold_ms: float = 5.0,
) -> Working:
    """Lower the gain around every over until the true peak is at or below the ceiling."""

    target = 10.0 ** ((ceiling_dbtp - _SAFETY_DB) / 20.0)
    ceiling = 10.0 ** (ceiling_dbtp / 20.0)
    # A window on both sides: the gain is already down before a peak arrives
    # (lookahead) and stays down until it has passed (hold).
    window = 2 * max(1, int(sample_rate * hold_ms / 1000.0)) + 1
    limited = samples
    for _ in range(_MAX_PASSES):
        peaks = oversampled_peaks(limited)
        if float(np.max(peaks)) <= ceiling:
            return limited
        nearby = maximum_filter1d(peaks, size=window, mode="constant", cval=0.0)
        gain = np.minimum(1.0, target / np.maximum(nearby, 1e-12))
        # Ramp instead of step: a gain that jumps each sample acts like a clipper and
        # adds treble (the 2026-12-04 Scratch limiter lifted 4.5-8.5 kHz by 0.8 dB).
        # Each smoothed value averages gains that already cover its own sample, so it
        # never reduces less than needed.
        gain = uniform_filter1d(gain, size=window, mode="nearest")
        limited = limited * gain

    final = 20.0 * np.log10(float(np.max(oversampled_peaks(limited))))
    if final <= ceiling_dbtp:
        return limited
    raise EnhancementError(
        f"True-peak limiting did not reach {ceiling_dbtp:+.1f} dBTP in {_MAX_PASSES} passes "
        f"(still {final:+.2f} dBTP). The input likely has extreme isolated spikes; inspect it "
        "with `audio-enhance analyze`."
    )
