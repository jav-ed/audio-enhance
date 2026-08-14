"""Installed command-line interface for audio and video enhancement."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

from audio_enhancement.batch import ProcessedFile, run_audio_batch, run_video_batch
from audio_enhancement.config import ProcessingConfig
from audio_enhancement.errors import EnhancementError


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audio-enhance",
        description="Enhance speech audio in WAV recordings or video files.",
        epilog=(
            "Examples:\n"
            "  audio-enhance audio ./Recordings --denoise\n"
            "  audio-enhance video ./Videos --no-denoise"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    subcommands = parser.add_subparsers(dest="media_type", required=True)

    audio_parser = subcommands.add_parser(
        "audio",
        help="Process one WAV file or the immediate WAV files in a directory.",
    )
    _add_common_arguments(audio_parser)

    video_parser = subcommands.add_parser(
        "video",
        help="Process one video file or the immediate supported videos in a directory.",
    )
    _add_common_arguments(video_parser)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    config = ProcessingConfig(
        denoise=args.denoise,
        delete_source=args.delete_source,
        output_dir=args.output,
    )

    try:
        if args.media_type == "audio":
            results = run_audio_batch(args.input, config)
        elif args.media_type == "video":
            results = run_video_batch(args.input, config)
        else:
            # argparse enforces the choices; reaching this branch is a programming error.
            raise RuntimeError(f"Unhandled media type: {args.media_type}")
    except EnhancementError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1

    _print_results(results)
    return 0


def _add_common_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("input", type=Path, help="Input file or non-recursive input directory.")
    denoise_group = parser.add_mutually_exclusive_group(required=True)
    denoise_group.add_argument(
        "--denoise",
        action="store_true",
        dest="denoise",
        help="Run DeepFilterNet before the shared filter chain.",
    )
    denoise_group.add_argument(
        "--no-denoise",
        action="store_false",
        dest="denoise",
        help="Skip DeepFilterNet and apply only the shared filter chain.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory. Defaults to an adjacent 1_Edit directory.",
    )
    parser.add_argument(
        "--delete-source",
        action="store_true",
        help="Delete each source only after its enhanced output is finalized.",
    )


def _print_results(results: list[ProcessedFile]) -> None:
    for result in results:
        deletion = " (source deleted)" if result.source_deleted else ""
        print(f"enhanced: {result.source} -> {result.output}{deletion}")
    print(f"completed: {len(results)} file(s)")


if __name__ == "__main__":
    raise SystemExit(main())
