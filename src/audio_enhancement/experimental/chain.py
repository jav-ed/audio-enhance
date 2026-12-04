"""Opt-in enhancement stages layered onto filters.py's own building blocks.

ExperimentalOptions() with every flag False reproduces apply_filter_chain's output
exactly: same calls, same order, same constants. Toggling nothing changes nothing.
This stays a secondary, explicit chain; filters.apply_filter_chain remains the
default for every existing caller (see Project_Manag/Live_Working/open_Issues.md
for the standing non-promotion constraint).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import partial

import numpy as np

from audio_enhancement.experimental.de_esser import apply_de_esser
from audio_enhancement.experimental.eq import air_shelf_eq, mud_cut_eq, presence_eq
from audio_enhancement.experimental.loudness import normalize_loudness
from audio_enhancement.filters import (
    FilterChain,
    FloatAudio,
    apply_limiter,
    compress_audio,
    high_pass_filter,
    normalize_peak,
    validate_mono_samples,
)


@dataclass(frozen=True, slots=True)
class ExperimentalOptions:
    """One flag per optional stage, each defaulting to off."""

    mud_cut_eq: bool = False
    presence_eq: bool = False
    air_shelf_eq: bool = False
    de_esser: bool = False
    gentle_compressor: bool = False
    loudness_normalize: bool = False
    loudness_target_lufs: float = -16.0


def apply_experimental_chain(
    samples: FloatAudio,
    sample_rate: int,
    options: ExperimentalOptions,
) -> FloatAudio:
    validate_mono_samples(samples, sample_rate)
    working = samples.astype(np.float64)

    working = high_pass_filter(working, cutoff_hz=80.0, sample_rate=sample_rate)

    if options.mud_cut_eq:
        working = mud_cut_eq(working, sample_rate)

    if options.gentle_compressor:
        working = compress_audio(
            working, sample_rate=sample_rate, threshold_db=-18.0, ratio=2.5,
            knee_width_db=12.0, attack_ms=10.0, release_ms=80.0,
        )
    else:
        working = compress_audio(
            working, sample_rate=sample_rate, threshold_db=-10.0, ratio=4.0,
            knee_width_db=18.0, attack_ms=5.0, release_ms=50.0,
        )

    if options.de_esser:
        working = apply_de_esser(working, sample_rate)

    if options.presence_eq:
        working = presence_eq(working, sample_rate)

    if options.air_shelf_eq:
        working = air_shelf_eq(working, sample_rate)

    working = apply_limiter(working, sample_rate=sample_rate, threshold_db=-1.0, lookahead_ms=5.0)

    if options.loudness_normalize:
        # A LUFS gain change, unlike peak-normalize, has no built-in ceiling, so the
        # limiter runs a second time to catch anything the loudness gain pushed over.
        working = normalize_loudness(working, sample_rate, target_lufs=options.loudness_target_lufs)
        working = apply_limiter(working, sample_rate=sample_rate, threshold_db=-1.0, lookahead_ms=5.0)
    else:
        working = normalize_peak(working, target_dbfs=-1.0)

    return np.ascontiguousarray(working, dtype=np.float32)


def make_experimental_chain(options: ExperimentalOptions) -> FilterChain:
    """Bind options into a (samples, sample_rate) -> samples callable."""

    return partial(apply_experimental_chain, options=options)
