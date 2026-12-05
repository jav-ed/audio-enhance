"""Measure, match and draw each version, then write the comparison folder."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date
import json
from pathlib import Path
import re
import shutil

from audio_enhancement.analysis.report import Goal, as_dict, measure
from audio_enhancement.analysis.source import load_signal
from audio_enhancement.compare.listening import matched_copy, matched_level_lufs, write_pcm16
from audio_enhancement.compare.page import render_page
from audio_enhancement.compare.visuals import loudness_curve, waveform_envelope
from audio_enhancement.errors import EnhancementError


# Written into every comparison folder; --replace only ever clears a folder that has it.
MARKER = "comparison.json"
_LISTEN_DIR = "listen"
# Keys 1 to 9 select a version on the page.
_MAX_VERSIONS = 9


@dataclass(frozen=True, slots=True)
class Version:
    path: Path
    name: str
    description: str = ""


def build_comparison(
    versions: list[Version],
    reference: Version | None,
    output_dir: Path,
    title: str,
    goal: Goal,
    replace: bool,
) -> Path:
    """Write index.html, listen/*.wav and comparison.json into output_dir; return the page."""

    everything = [reference, *versions] if reference else list(versions)
    _require_valid_versions(everything)
    _prepare_output(output_dir, replace)

    signals = [load_signal(version.path) for version in everything]
    measurements = [measure(signal) for signal in signals]
    reference_measurement = measurements[0] if reference else None
    level = matched_level_lufs(measurements)

    entries: list[dict[str, object]] = []
    for index, (version, signal, measurement) in enumerate(zip(everything, signals, measurements)):
        copy = matched_copy(signal.samples, measurement, level)
        listen_file = f"{_LISTEN_DIR}/{index + 1:02d}_{_slug(version.name)}.wav"
        write_pcm16(output_dir / listen_file, copy, signal.sample_rate)
        lows, highs = waveform_envelope(copy)
        entries.append({
            "name": version.name,
            "description": version.description,
            "source": str(signal.path),
            "file": listen_file,
            "duration_seconds": len(copy) / signal.sample_rate,
            "is_reference": reference is not None and index == 0,
            "analysis": as_dict(measurement, reference_measurement, goal),
            "waveform": {"low": lows, "high": highs},
            "loudness_lufs": loudness_curve(copy, signal.sample_rate),
        })

    data: dict[str, object] = {
        "title": title,
        "created": date.today().isoformat(),
        "listen_lufs": round(level, 1),
        "goal": asdict(goal),
        "reference": reference.name if reference else None,
        "entries": entries,
    }
    (output_dir / MARKER).write_text(json.dumps(data, indent=1), encoding="utf-8")
    page = output_dir / "index.html"
    page.write_text(render_page(data, title), encoding="utf-8")
    return page


def _require_valid_versions(everything: list[Version]) -> None:
    if not 2 <= len(everything) <= _MAX_VERSIONS:
        raise EnhancementError(
            f"A comparison needs 2 to {_MAX_VERSIONS} versions (the reference counts), "
            f"got {len(everything)}."
        )
    names = [version.name for version in everything]
    duplicates = sorted({name for name in names if names.count(name) > 1})
    if duplicates:
        raise EnhancementError(
            f"Version names must be unique, repeated: {', '.join(duplicates)}. "
            "Rename the files or the versions."
        )


def _prepare_output(output_dir: Path, replace: bool) -> None:
    if not output_dir.exists():
        output_dir.mkdir(parents=True)
        return
    if not output_dir.is_dir():
        raise EnhancementError(f"Comparison output '{output_dir}' exists and is not a folder.")
    if not any(output_dir.iterdir()):
        return
    if not (output_dir / MARKER).exists():
        raise EnhancementError(
            f"Refusing to write into '{output_dir}': it holds other files and no {MARKER}. "
            "Choose a new or empty folder."
        )
    if not replace:
        raise EnhancementError(
            f"'{output_dir}' already holds a comparison. Pass --replace to rebuild it, "
            "or choose another folder."
        )
    # Remove only what an earlier build wrote; anything else in the folder stays.
    listen_dir = output_dir / _LISTEN_DIR
    if listen_dir.exists():
        shutil.rmtree(listen_dir)
    for name in (MARKER, "index.html"):
        (output_dir / name).unlink(missing_ok=True)


def _slug(name: str) -> str:
    slug = re.sub(r"[^A-Za-z0-9]+", "_", name).strip("_").lower()
    if not slug:
        raise EnhancementError(f"Version name {name!r} has no letters or digits to name its file by.")
    return slug
