"""Validated configuration shared by audio and video batch processing."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class ProcessingConfig:
    """Operator choices that affect enhancement and source retention."""

    denoise: bool
    delete_source: bool = False
    output_dir: Path | None = None
