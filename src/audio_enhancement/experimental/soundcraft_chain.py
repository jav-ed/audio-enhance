"""SoundCraft-backed equivalent of chain.py's six toggleable stages.

Shells out to soundcraft-cli for the stages that have a real plugin equivalent there
(EQ bands, de-esser, compressor, maximizer). SoundCraft has no integrated-loudness
plugin, so the loudness-normalize tail reuses the exact same Python code as chain.py's
own chain, keeping that one stage identical across both engines for a fair comparison.
Separate from soundcraft.py's apply_soundcraft_chain (the production, fixed
`--filter-backend soundcraft` chain): that one always includes a de-esser and is not
touched by this module. See Project_Manag/Docs/Investigation/experimental_Python_Chain.md.
"""

from __future__ import annotations

from functools import partial
from typing import Any

import numpy as np

from audio_enhancement.experimental.chain import ExperimentalOptions
from audio_enhancement.experimental.loudness import normalize_loudness
from audio_enhancement.filters import (
    FilterChain,
    FloatAudio,
    apply_limiter,
    normalize_peak,
    validate_mono_samples,
)
from audio_enhancement.soundcraft import bounce_through_soundcraft

_TRACK_NAME = "source"

# Lower than the 6-9kHz typical default, matching the male-voice sibilant range used by
# experimental/de_esser.py; this plugin dips a high shelf near 0.8x this frequency rather
# than ducking a fixed band, so the numbers aren't meant to match that module exactly.
_DEESSER_PARAMS: dict[str, Any] = {"freq": 4500, "range": 12, "threshold": -30}


def _compressor_params(gentle: bool) -> dict[str, Any]:
    if gentle:
        return {"threshold": -18, "ratio": 2.5, "attack": 10, "release": 80, "knee": 12, "makeup": 0}
    return {"threshold": -10, "ratio": 4, "attack": 5, "release": 50, "knee": 18, "makeup": 0}


def _build_chain_commands(
    options: ExperimentalOptions,
    deesser_params: dict[str, Any] | None = None,
) -> tuple[tuple[str, dict[str, Any]], ...]:
    """Mirror chain.py's stage order: cut-EQ before compression, boost-EQ after, so the
    only real variable between engines is which one executes the shaping, not the order.

    deesser_params overrides _DEESSER_PARAMS's placeholder values, e.g. to compare a
    deliberately tuned threshold/range/freq against the untuned defaults.
    """

    commands: list[tuple[str, dict[str, Any]]] = []
    slot = 0

    eq1_params: dict[str, Any] = {"hpf_on": 1, "hpf_freq": 80}
    if options.mud_cut_eq:
        eq1_params |= {"low_mid_freq": 300, "low_mid_gain": -3, "low_mid_q": 1.0}
    commands.append(("mix.insert", {"track": _TRACK_NAME, "slot": slot, "plugin": "eq_7band"}))
    commands.append(("mix.insert_params", {"track": _TRACK_NAME, "slot": slot, "params": eq1_params}))
    slot += 1

    commands.append((
        "mix.insert",
        {"track": _TRACK_NAME, "slot": slot, "plugin": "compressor", "params": _compressor_params(options.gentle_compressor)},
    ))
    slot += 1

    if options.de_esser:
        commands.append((
            "mix.insert",
            {"track": _TRACK_NAME, "slot": slot, "plugin": "de_esser", "params": deesser_params or _DEESSER_PARAMS},
        ))
        slot += 1

    if options.presence_eq or options.air_shelf_eq:
        eq2_params: dict[str, Any] = {}
        if options.presence_eq:
            eq2_params |= {"mid_freq": 2500, "mid_gain": 1.5, "mid_q": 1.0}
        if options.air_shelf_eq:
            eq2_params |= {"high_shelf_freq": 9500, "high_shelf_gain": 2.0, "high_shelf_q": 0.707}
        commands.append(("mix.insert", {"track": _TRACK_NAME, "slot": slot, "plugin": "eq_7band"}))
        commands.append(("mix.insert_params", {"track": _TRACK_NAME, "slot": slot, "params": eq2_params}))
        slot += 1

    commands.append((
        "mix.insert",
        {"track": _TRACK_NAME, "slot": slot, "plugin": "maximizer", "params": {"threshold": 0, "ceiling": -1, "release": 50}},
    ))
    return tuple(commands)


def apply_experimental_soundcraft_chain(
    samples: FloatAudio,
    sample_rate: int,
    options: ExperimentalOptions,
    deesser_params: dict[str, Any] | None = None,
) -> FloatAudio:
    validate_mono_samples(samples, sample_rate)
    bounced = bounce_through_soundcraft(samples, sample_rate, _build_chain_commands(options, deesser_params))
    working = bounced.astype(np.float64)

    if options.loudness_normalize:
        working = normalize_loudness(working, sample_rate, target_lufs=options.loudness_target_lufs)
        working = apply_limiter(working, sample_rate=sample_rate, threshold_db=-1.0, lookahead_ms=5.0)
    else:
        working = normalize_peak(working, target_dbfs=-1.0)

    return np.ascontiguousarray(working, dtype=np.float32)


def make_experimental_soundcraft_chain(options: ExperimentalOptions) -> FilterChain:
    """Bind options into a (samples, sample_rate) -> samples callable."""

    return partial(apply_experimental_soundcraft_chain, options=options)
