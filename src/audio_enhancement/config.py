"""Validated configuration shared by audio and video batch processing."""

from dataclasses import dataclass
from pathlib import Path
from typing import Literal


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    """Operator choices that affect enhancement and source retention."""

    denoise: bool
    delete_source: bool = False
    output_dir: Path | None = None
    # "voice" (default since 2026-12-05) is voice_chain.py, chosen by listening test.
    # "classic" is filters.py's former default chain; "soundcraft" shells out to
    # soundcraft-cli, still under evaluation (Project_Manag/Docs/Investigation/Soundcraft/).
    chain: Literal["voice", "classic", "soundcraft"] = "voice"
    # Delivery loudness; only the voice chain has a loudness target. None means its default.
    target_lufs: float | None = None
