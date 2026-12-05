"""`audio-enhance compare`: build a listening page for several versions of one recording."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

from audio_enhancement.analysis.report import Goal
from audio_enhancement.compare.build import Version, build_comparison
from audio_enhancement.errors import EnhancementError


def build_parser() -> argparse.ArgumentParser:
    defaults = Goal()
    parser = argparse.ArgumentParser(
        prog="audio-enhance compare",
        description=(
            "Write a listening page that compares versions of one recording: one player that\n"
            "switches versions at the same moment, blind mode, the waveform and loudness over\n"
            "time of each version, and the goal scorecard from `audio-enhance analyze`.\n"
            "Every version plays at the same loudness. Open OUT/index.html in a browser."
        ),
        epilog=(
            "Examples:\n"
            "  audio-enhance compare 1_Edit/voice.wav --reference voice.wav --out Compare\n"
            "  audio-enhance compare a.wav b.wav --reference voice.wav --out Compare --replace \\\n"
            "    --describe 'a=Default chain' --describe 'b=Brighter EQ'"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("files", type=Path, nargs="+", help="Versions to compare (WAV or video).")
    parser.add_argument("--reference", type=Path, help="The original; shown first and used for band changes.")
    parser.add_argument("--out", type=Path, required=True, help="New or empty folder for the page.")
    parser.add_argument("--title", default="Audio comparison", help="Page title.")
    parser.add_argument("--describe", action="append", default=[], metavar="NAME=TEXT",
                        help="A line shown under a version; NAME is the file name without extension.")
    parser.add_argument("--replace", action="store_true", help="Rebuild a folder that already holds a comparison.")
    parser.add_argument("--target-lufs", type=float, default=defaults.lufs,
                        help=f"Delivery loudness for the scorecard (default {defaults.lufs}).")
    parser.add_argument("--ceiling-dbtp", type=float, default=defaults.ceiling_dbtp,
                        help=f"True-peak ceiling for the scorecard (default {defaults.ceiling_dbtp}).")
    return parser


def main(argv: Sequence[str]) -> int:
    args = build_parser().parse_args(list(argv))
    try:
        descriptions = _parse_descriptions(args.describe)
        versions = [Version(path, path.stem, descriptions.pop(path.stem, "")) for path in args.files]
        reference = None
        if args.reference:
            reference = Version(args.reference, args.reference.stem, descriptions.pop(args.reference.stem, ""))
        if descriptions:
            raise EnhancementError(
                f"--describe names no given file: {', '.join(sorted(descriptions))}. "
                "Use the file name without its extension."
            )
        page = build_comparison(
            versions, reference, args.out, args.title,
            Goal(lufs=args.target_lufs, ceiling_dbtp=args.ceiling_dbtp), args.replace,
        )
    except EnhancementError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    print(f"comparison: {page}")
    return 0


def _parse_descriptions(items: list[str]) -> dict[str, str]:
    descriptions: dict[str, str] = {}
    for item in items:
        name, separator, text = item.partition("=")
        if not separator or not name:
            raise EnhancementError(f"--describe expects NAME=TEXT, got {item!r}.")
        descriptions[name] = text
    return descriptions
