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
    # "soundcraft" is a secondary, still-evaluated backend (see
    # Project_Manag/Docs/Investigation/Soundcraft/; "python" (default)
    # is filters.py's hand-rolled chain and never changes for existing callers.
    filter_backend: Literal["python", "soundcraft"] = "python"
