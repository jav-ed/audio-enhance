"""The voice chain: the default since 2026-12-05 (chain "E", chosen by listening test).

Every value traces back to a measured problem in our recordings, see
Project_Manag/Docs/Investigation/Voice_Workflow/ (diagnosis.md, options.md, results.md).
It runs in two parts around the denoiser, wired by batch.py:

1. level_for_processing, before the denoiser: brings every recording to one working
   loudness, so each threshold after it means the same for a quiet or a hot take.
2. DeepFilterNet with its attenuation capped (DENOISE_ATTENUATION_LIMIT_DB).
3. make_voice_chain's chain, after the denoiser: tone, dynamics, delivery level.
"""

from __future__ import annotations

import numpy as np

from audio_enhancement.filters import (
    FilterChain,
    FloatAudio,
    compress_audio,
    high_pass_filter,
    validate_mono_samples,
)
from audio_enhancement.stages.de_esser import apply_de_esser
from audio_enhancement.stages.eq import air_shelf_eq, mud_cut_eq, presence_eq
from audio_enhancement.stages.loudness import normalize_loudness
from audio_enhancement.stages.true_peak import true_peak_limit


WORKING_LUFS = -23.0
# A full-strength denoise sounded "watery" in prior art (CrispVoice); 18 dB still
# drops the pauses well down while leaving word endings and breaths intact.
DENOISE_ATTENUATION_LIMIT_DB = 18.0
# -16 LUFS mono: Apple Podcasts' target, and about -13 LUFS once a platform plays it
# on two speakers, at or above YouTube's -14. See gain_Levels.md and goal.md.
DELIVERY_LUFS = -16.0
CEILING_DBTP = -1.0


def level_for_processing(samples: FloatAudio, sample_rate: int) -> FloatAudio:
    validate_mono_samples(samples, sample_rate)
    leveled = normalize_loudness(samples.astype(np.float64), sample_rate, WORKING_LUFS)
    return np.ascontiguousarray(leveled, dtype=np.float32)


def make_voice_chain(target_lufs: float = DELIVERY_LUFS, ceiling_dbtp: float = CEILING_DBTP) -> FilterChain:
    def apply(samples: FloatAudio, sample_rate: int) -> FloatAudio:
        return apply_voice_chain(samples, sample_rate, target_lufs, ceiling_dbtp)

    return apply


def apply_voice_chain(
    samples: FloatAudio,
    sample_rate: int,
    target_lufs: float = DELIVERY_LUFS,
    ceiling_dbtp: float = CEILING_DBTP,
) -> FloatAudio:
    """Expects audio at WORKING_LUFS (level_for_processing ran, then the denoiser)."""

    validate_mono_samples(samples, sample_rate)
    working = samples.astype(np.float64)

    # Rumble only: a gentle 2nd-order Butterworth at 70 Hz (-2 dB at 80 Hz, flat by
    # 150 Hz) keeps the chest of the voice.
    working = high_pass_filter(working, cutoff_hz=70.0, sample_rate=sample_rate, order=2)
    # Corrective EQ before dynamics: 160-300 Hz was the loudest, boomy band.
    working = mud_cut_eq(working, sample_rate, frequency_hz=260.0, gain_db=-3.0, q=1.1)
    # Gentle leveling; the threshold assumes the working loudness above.
    working = compress_audio(
        working, sample_rate=sample_rate, threshold_db=-24.0, ratio=2.5,
        knee_width_db=10.0, attack_ms=12.0, release_ms=120.0,
    )
    # De-ess after compression and before any treble boost.
    working = apply_de_esser(
        working, sample_rate, band_low_hz=4500.0, band_high_hz=8500.0, threshold_db=-36.0, ratio=4.0,
    )
    # Clarity and air: presence sat about 27 dB under the low-mids in the source.
    working = presence_eq(working, sample_rate, frequency_hz=3200.0, gain_db=2.5, q=0.8)
    working = air_shelf_eq(working, sample_rate, frequency_hz=10000.0, gain_db=2.0)
    # Deliver: loudness target first, then the true-peak ceiling, since a LUFS gain
    # has no peak guarantee of its own.
    working = normalize_loudness(working, sample_rate, target_lufs)
    working = true_peak_limit(working, sample_rate, ceiling_dbtp)
    return np.ascontiguousarray(working, dtype=np.float32)
