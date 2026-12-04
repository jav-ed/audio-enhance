"""Experimental SoundCraft-backed filter chain: a secondary alternative to filters.py.

Shells out to soundcraft-cli's built-in high-pass, de-esser, compressor and maximizer
plugins instead of this project's hand-rolled DSP chain. Opt in only with
`--filter-backend soundcraft`; filters.py remains the default for every existing
caller. Still under evaluation: see
Project_Manag/Docs/Investigation/Soundcraft/.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
from typing import Any

import numpy as np
from scipy.io import wavfile

from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import FloatAudio


_TRACK_NAME = "source"

# Mirrors the chain and parameters measured in the 2026-10-22 listening comparison
# (see the Investigation doc above): 80 Hz high-pass, de-esser at its defaults, a
# compressor matched to filters.py's own settings, and a maximizer for peak safety.
_CHAIN_COMMANDS: tuple[tuple[str, dict[str, Any]], ...] = (
    ("mix.insert", {"track": _TRACK_NAME, "slot": 0, "plugin": "eq_7band"}),
    ("mix.insert_params", {"track": _TRACK_NAME, "slot": 0, "params": {"hpf_on": 1, "hpf_freq": 80}}),
    ("mix.insert", {"track": _TRACK_NAME, "slot": 1, "plugin": "de_esser"}),
    (
        "mix.insert",
        {
            "track": _TRACK_NAME,
            "slot": 2,
            "plugin": "compressor",
            "params": {"threshold": -10, "ratio": 4, "attack": 5, "release": 50, "knee": 18, "makeup": 0},
        },
    ),
    (
        "mix.insert",
        {
            "track": _TRACK_NAME,
            "slot": 3,
            "plugin": "maximizer",
            "params": {"threshold": 0, "ceiling": -1, "release": 50},
        },
    ),
)


def apply_soundcraft_chain(samples: FloatAudio, sample_rate: int) -> FloatAudio:
    """Run the fixed high-pass/de-esser/compressor/maximizer chain through soundcraft-cli."""

    return bounce_through_soundcraft(samples, sample_rate, _CHAIN_COMMANDS)


def bounce_through_soundcraft(
    samples: FloatAudio,
    sample_rate: int,
    chain_commands: tuple[tuple[str, dict[str, Any]], ...],
) -> FloatAudio:
    """Import `samples` into a fresh soundcraft-cli session, run `chain_commands` in order on
    one track, and return the bounced mono mix. Shared by apply_soundcraft_chain and
    experimental.soundcraft_chain so both build the same session/bounce plumbing once.
    """

    binary = _require_soundcraft_cli()
    with tempfile.TemporaryDirectory() as workdir:
        source_path = Path(workdir) / f"{_TRACK_NAME}.wav"
        bounced_path = Path(workdir) / "bounced.wav"
        wavfile.write(source_path, sample_rate, samples)

        arguments = [binary, "run"]
        arguments += [
            "--cmd",
            _command("session.new", {"sample_rate": sample_rate, "bit_depth": 24, "template": "blank"}),
        ]
        arguments += ["--cmd", _command("file.import_audio", {"path": str(source_path)})]
        for command, params in chain_commands:
            arguments += ["--cmd", _command(command, params)]
        arguments += ["--bounce", str(bounced_path)]

        result = subprocess.run(arguments, capture_output=True, text=True, check=False)
        if result.returncode != 0:
            raise EnhancementError(f"soundcraft-cli chain failed: {result.stderr.strip()}")

        bounce_rate, bounced_samples = wavfile.read(bounced_path)

    if bounce_rate != sample_rate:
        raise EnhancementError(
            f"soundcraft-cli returned sample rate {bounce_rate}, expected {sample_rate}."
        )

    mono = _to_mono_float32(bounced_samples)
    if len(mono) != len(samples):
        raise EnhancementError(
            f"soundcraft-cli changed the sample count: {len(samples)} -> {len(mono)}."
        )
    return mono


def _command(command: str, params: dict[str, Any]) -> str:
    return f"{command}={json.dumps(params)}"


def _require_soundcraft_cli() -> str:
    binary = shutil.which("soundcraft-cli")
    if binary is None:
        raise EnhancementError(
            "soundcraft-cli was not found on PATH. On javPc it is built from source "
            "and installed into ~/.local/bin by the Artcraft repository: run `just update soundcraft` in "
            "/home/jav/Schreibtisch/Javed/0_Right_Sirat/1_Code/02_Online_Presence/05_Content/04_Artcraft, "
            "then confirm with `soundcraft-cli --version`. See "
            "Project_Manag/Docs/Setup/soundcraft_Install.md."
        )
    return binary


def _to_mono_float32(samples: np.ndarray) -> FloatAudio:
    if np.issubdtype(samples.dtype, np.integer):
        samples = samples.astype(np.float32) / float(np.iinfo(samples.dtype).max)
    else:
        samples = samples.astype(np.float32)
    if samples.ndim == 2:
        # The session's main bus defaults to stereo even for a mono import, so a mono
        # source bounces back as dual-mono stereo, not a true mono file (see the
        # Investigation doc). Fold it back down; both channels are identical here.
        samples = samples.mean(axis=1, dtype=np.float32)
    return np.ascontiguousarray(samples, dtype=np.float32)
