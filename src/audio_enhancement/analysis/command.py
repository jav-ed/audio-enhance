"""`audio-enhance analyze`: measure files and check them against the voice-workflow goal."""

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
from typing import Sequence

from audio_enhancement.analysis.report import (
    Goal,
    Measurement,
    as_dict,
    band_changes_db,
    check_goal,
    measure,
)
from audio_enhancement.analysis.source import load_signal
from audio_enhancement.analysis.spectrum import BANDS
from audio_enhancement.errors import EnhancementError


def build_parser() -> argparse.ArgumentParser:
    defaults = Goal()
    parser = argparse.ArgumentParser(
        prog="audio-enhance analyze",
        description=(
            "Measure WAV or video files without changing them: integrated loudness, true peak,\n"
            "loudness range, pause floor and tonal balance (body, presence, sibilance, air).\n"
            "Each file is checked against the voice-workflow goal; the warmth, clarity and\n"
            "sibilance checks need --reference (the unprocessed original)."
        ),
        epilog=(
            "Examples:\n"
            "  audio-enhance analyze out.wav\n"
            "  audio-enhance analyze 1_Edit/*.wav --reference voice.wav\n"
            "  audio-enhance analyze out.wav --reference voice.wav --json"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", type=Path, nargs="+", help="WAV or video files to measure.")
    parser.add_argument("--reference", type=Path, help="The original, for band changes.")
    parser.add_argument("--json", action="store_true", help="Print one JSON document instead of a table.")
    parser.add_argument("--target-lufs", type=float, default=defaults.lufs,
                        help=f"Delivery loudness (default {defaults.lufs}).")
    parser.add_argument("--ceiling-dbtp", type=float, default=defaults.ceiling_dbtp,
                        help=f"True-peak ceiling (default {defaults.ceiling_dbtp}).")
    return parser


def main(argv: Sequence[str]) -> int:
    args = build_parser().parse_args(list(argv))
    goal = Goal(lufs=args.target_lufs, ceiling_dbtp=args.ceiling_dbtp)
    try:
        reference = measure(load_signal(args.reference)) if args.reference else None
        measurements = {path: measure(load_signal(path)) for path in args.files}
    except EnhancementError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    if args.json:
        document = {
            "reference": str(args.reference) if args.reference else None,
            "goal": asdict(goal),
            "files": {str(path): as_dict(m, reference, goal) for path, m in measurements.items()},
        }
        print(json.dumps(document, indent=2))
    else:
        print(format_table(measurements, reference, goal, args.reference))
    return 0


def format_table(
    measurements: dict[Path, Measurement],
    reference: Measurement | None,
    goal: Goal,
    reference_path: Path | None,
) -> str:
    band_note = (
        f"bands: change against the reference {reference_path}"
        if reference is not None
        else "bands: level relative to the 300-1200 Hz core (pass --reference for changes)"
    )
    header = ["file", "LUFS", "dBTP", "LRA", "pause", *BANDS, "goal"]
    rows = [header]
    for path, measurement in measurements.items():
        bands = band_changes_db(measurement, reference) if reference else measurement.bands_db
        failed = [check.criterion for check in check_goal(measurement, reference, goal) if not check.passed]
        rows.append([
            path.name,
            f"{measurement.lufs:.1f}",
            f"{measurement.true_peak_dbtp:+.2f}",
            f"{measurement.loudness_range_lu:.1f}",
            f"{measurement.pause_floor_db:+.1f}",
            *(f"{bands[name]:+.1f}" for name in BANDS),
            "fails " + ", ".join(failed) if failed else "passes",
        ])

    widths = [max(len(row[column]) for row in rows) for column in range(len(header))]
    lines = [
        "  ".join(cell.ljust(width) if column in (0, len(header) - 1) else cell.rjust(width)
                  for column, (cell, width) in enumerate(zip(row, widths))).rstrip()
        for row in rows
    ]
    legend = (
        f"goal: 1 pauses <= {goal.max_pause_floor_db:+.0f} dB, 2 body >= {-goal.max_body_loss_db:+.0f} dB, "
        f"3a presence raised, 3b sibilance <= presence boost, 4 LRA <= {goal.max_loudness_range_lu:.0f} LU, "
        f"5a {goal.lufs:.1f} +/- {goal.lufs_tolerance} LUFS, 5b <= {goal.ceiling_dbtp:+.1f} dBTP. "
        "Criterion 6 is your listening test."
    )
    return "\n".join([band_note, "", *lines, "", legend])
