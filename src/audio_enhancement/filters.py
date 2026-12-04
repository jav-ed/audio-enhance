"""Shared mono speech-processing filters."""

from collections import deque
from typing import Protocol

import numpy as np
from numpy.typing import NDArray
from scipy.signal import butter, sosfilt

from audio_enhancement.errors import EnhancementError


FloatAudio = NDArray[np.float32]
FloatWorkingAudio = NDArray[np.float64]


class FilterChain(Protocol):
    """A drop-in alternative to apply_filter_chain's (samples, sample_rate) -> samples contract."""

    def __call__(self, samples: FloatAudio, sample_rate: int) -> FloatAudio: ...


def apply_filter_chain(samples: FloatAudio, sample_rate: int) -> FloatAudio:
    """Apply the established high-pass, compressor, limiter, normalizer chain."""

    validate_mono_samples(samples, sample_rate)
    working = samples.astype(np.float64)

    filtered = high_pass_filter(working, cutoff_hz=80.0, sample_rate=sample_rate)
    compressed = compress_audio(
        filtered,
        sample_rate=sample_rate,
        threshold_db=-10.0,
        ratio=4.0,
        knee_width_db=18.0,
        attack_ms=5.0,
        release_ms=50.0,
    )
    limited = apply_limiter(
        compressed,
        sample_rate=sample_rate,
        threshold_db=-1.0,
        lookahead_ms=5.0,
    )
    normalized = normalize_peak(limited, target_dbfs=-1.0)

    return np.ascontiguousarray(normalized, dtype=np.float32)


def high_pass_filter(
    samples: FloatWorkingAudio,
    cutoff_hz: float,
    sample_rate: int,
    order: int = 4,
) -> FloatWorkingAudio:
    """Rumble cut whose -3 dB point is `cutoff_hz` itself.

    Butterworth, not Chebyshev type II: cheby2 reads its frequency as the stopband
    edge, so the former "80 Hz" filter was -60 dB at 80 Hz and -12 dB at 150 Hz and
    removed the voice's chest. Order 4 at 80 Hz: -24 dB at 40 Hz, flat from ~120 Hz.
    """

    if samples.size < order * 10:
        raise EnhancementError(
            "Audio is too short for the configured high-pass filter: "
            f"received {samples.size} samples, require at least {order * 10}."
        )

    normalized_cutoff = cutoff_hz / (0.5 * sample_rate)
    if not 0.0 < normalized_cutoff < 1.0:
        raise EnhancementError(
            f"High-pass cutoff {cutoff_hz} Hz is invalid for sample rate {sample_rate} Hz."
        )

    sections = butter(order, normalized_cutoff, btype="high", analog=False, output="sos")
    return np.asarray(sosfilt(sections, samples), dtype=np.float64)


def compress_audio(
    samples: FloatWorkingAudio,
    sample_rate: int,
    threshold_db: float,
    ratio: float,
    knee_width_db: float,
    attack_ms: float,
    release_ms: float,
) -> FloatWorkingAudio:
    if ratio <= 1.0:
        raise EnhancementError(f"Compression ratio must exceed 1.0, got {ratio}.")
    if knee_width_db <= 0.0:
        raise EnhancementError(f"Compression knee must be positive, got {knee_width_db} dB.")

    level_db = 20.0 * np.log10(np.abs(samples) + 1e-10)
    lower_knee = threshold_db - knee_width_db / 2.0
    upper_knee = threshold_db + knee_width_db / 2.0
    ratio_factor = 1.0 - 1.0 / ratio

    gain_reduction = np.zeros_like(level_db)
    above_knee = level_db > upper_knee
    inside_knee = (level_db >= lower_knee) & ~above_knee
    gain_reduction[above_knee] = (level_db[above_knee] - threshold_db) * ratio_factor
    gain_reduction[inside_knee] = (
        (level_db[inside_knee] - threshold_db + knee_width_db / 2.0) ** 2
        / (2.0 * knee_width_db)
        * ratio_factor
    )

    attack_samples = max(1, int(attack_ms * sample_rate / 1000.0))
    release_samples = max(1, int(release_ms * sample_rate / 1000.0))
    envelope = _smooth_gain_reduction(gain_reduction, attack_samples, release_samples)
    return samples * np.power(10.0, -envelope / 20.0)


def apply_limiter(
    samples: FloatWorkingAudio,
    sample_rate: int,
    threshold_db: float,
    lookahead_ms: float,
) -> FloatWorkingAudio:
    lookahead_samples = max(1, int(sample_rate * lookahead_ms / 1000.0))
    future_peaks = _forward_window_maximum(np.abs(samples), lookahead_samples)
    threshold = 10.0 ** (threshold_db / 20.0)

    gains = np.ones_like(samples)
    above_threshold = future_peaks > threshold
    gains[above_threshold] = threshold / future_peaks[above_threshold]
    return samples * gains


def normalize_peak(samples: FloatWorkingAudio, target_dbfs: float) -> FloatWorkingAudio:
    current_peak = float(np.max(np.abs(samples)))
    if current_peak <= np.finfo(np.float64).eps:
        raise EnhancementError("Audio is silent after processing and cannot be peak-normalized.")

    target_peak = 10.0 ** (target_dbfs / 20.0)
    return samples * (target_peak / current_peak)


def _smooth_gain_reduction(
    gain_reduction: FloatWorkingAudio,
    attack_samples: int,
    release_samples: int,
) -> FloatWorkingAudio:
    envelope = np.zeros_like(gain_reduction)
    attack_step = 1.0 / attack_samples
    release_step = 1.0 / release_samples

    for index in range(1, gain_reduction.size):
        previous = envelope[index - 1]
        current = gain_reduction[index]
        if current > previous:
            envelope[index] = min(current, previous + attack_step)
        else:
            envelope[index] = max(current, previous - release_step)

    return envelope


def _forward_window_maximum(values: FloatWorkingAudio, window_size: int) -> FloatWorkingAudio:
    maxima = np.empty_like(values)
    candidates: deque[int] = deque()

    initial_end = min(window_size, values.size)
    for index in range(initial_end):
        while candidates and values[candidates[-1]] <= values[index]:
            candidates.pop()
        candidates.append(index)

    for index in range(values.size):
        maxima[index] = values[candidates[0]]
        if candidates[0] == index:
            candidates.popleft()

        incoming = index + window_size
        if incoming >= values.size:
            continue
        while candidates and values[candidates[-1]] <= values[incoming]:
            candidates.pop()
        candidates.append(incoming)

    return maxima


def validate_mono_samples(samples: FloatAudio, sample_rate: int) -> None:
    """Shared input validation, reused by experimental.py's chain as well."""

    if samples.dtype != np.float32 or samples.ndim != 1:
        raise EnhancementError(
            "Filter input must be one-dimensional float32 mono audio; "
            f"got dtype {samples.dtype} and shape {samples.shape}."
        )
    if samples.size == 0:
        raise EnhancementError("Filter input contains no samples.")
    if sample_rate <= 0:
        raise EnhancementError(f"Sample rate must be positive, got {sample_rate}.")
    if not np.isfinite(samples).all():
        raise EnhancementError("Filter input contains NaN or infinite values.")
