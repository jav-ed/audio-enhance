"""Installed command-line interface for audio and video enhancement."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys
from typing import Sequence

from audio_enhancement.analysis import command as analyze_command
from audio_enhancement.compare import command as compare_command
from audio_enhancement.batch import ProcessedFile, run_audio_batch, run_video_batch
from audio_enhancement.config import ProcessingConfig
from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.discovery import VIDEO_EXTENSIONS, detect_file_media_type


_PROCESSING_HELP = (
    "The default voice chain converts to mono, sets one working level, cuts rumble and\n"
    "mud, levels gently, tames sibilance, adds presence and air, then delivers at\n"
    "-16 LUFS with a -1 dBTP true-peak ceiling. --chain classic runs the former chain.\n"
    "Choose --denoise to also reduce background noise, or --no-denoise to skip\n"
    "that step. One of these flags is required."
)

_VIDEO_HELP = (
    "Video frames are copied without re-encoding or FPS conversion.\n"
    "VFR (variable frame rate) input uses MKV output; CFR (constant frame rate)\n"
    "input keeps its original container extension."
)


def build_parser(*, single_file: bool = False) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audio-enhance",
        usage=(
            "%(prog)s FILE [options]\n       %(prog)s {audio,video} INPUT [options]\n"
            "       %(prog)s analyze FILE... [--reference ORIGINAL]\n"
            "       %(prog)s compare FILE... --out FOLDER [--reference ORIGINAL]"
            if single_file else None
        ),
        description=(
            "Enhance speech audio in WAV recordings or video files.\n\n"
            "Pass a single file to detect its media type from the extension.\n"
            "For folders, choose audio (WAV only) or video (supported videos only).\n"
            "Only files directly inside the folder are processed. Explicit audio/video\n"
            "modes also accept a single file.\n\n"
            f"{_PROCESSING_HELP}\n\n{_VIDEO_HELP}"
        ),
        epilog=(
            "Examples:\n"
            "  audio-enhance ./voice.wav --denoise\n"
            "  audio-enhance ./0.mp4 --no-denoise\n"
            "  audio-enhance video ./Videos --denoise\n"
            "  audio-enhance audio ./Recordings --no-denoise\n"
            "  audio-enhance video --help\n"
            "  audio-enhance analyze 1_Edit/voice.wav --reference voice.wav\n"
            "  audio-enhance compare 1_Edit/voice.wav --reference voice.wav --out Compare\n\n"
            "Relative paths use your current directory. Output defaults to 1_Edit\n"
            "beside the input file or inside the input directory. Sources are kept\n"
            "unless --delete-source is supplied."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    if single_file:
        _add_common_arguments(parser, single_file=True)
        parser.set_defaults(media_type=None)
        return parser

    subcommands = parser.add_subparsers(dest="media_type", required=True)

    audio_parser = subcommands.add_parser(
        "audio",
        help="Process one WAV file or the immediate WAV files in a directory.",
        description=(
            "Enhance speech in a WAV file or directory of WAV files.\n"
            "Folders process only WAV files directly inside them; subdirectories are skipped.\n\n"
            f"{_PROCESSING_HELP}"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common_arguments(audio_parser)

    video_parser = subcommands.add_parser(
        "video",
        help="Process one video file or the immediate supported videos in a directory.",
        description=(
            "Enhance speech in a video file or directory of video files.\n"
            f"Supported extensions: {', '.join(sorted(VIDEO_EXTENSIONS))}.\n"
            "Folders process only these files directly inside them; subdirectories are skipped.\n\n"
            f"{_PROCESSING_HELP}\n\n{_VIDEO_HELP}"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    _add_common_arguments(video_parser)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    arguments = list(sys.argv[1:] if argv is None else argv)
    # Measuring and comparing are their own commands with their own options; they never
    # process audio.
    if arguments and arguments[0] == "analyze":
        return analyze_command.main(arguments[1:])
    if arguments and arguments[0] == "compare":
        return compare_command.main(arguments[1:])
    explicit_mode = bool(arguments and arguments[0] in {"audio", "video"})
    parser = build_parser(single_file=not explicit_mode)
    args = parser.parse_args(arguments)
    config = ProcessingConfig(
        denoise=args.denoise,
        delete_source=args.delete_source,
        output_dir=args.output,
        chain=args.chain,
        target_lufs=args.target_lufs,
    )

    try:
        if args.media_type is None:
            # Automatic detection is restricted to one file; batches require intent.
            args.media_type = detect_file_media_type(args.input)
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


def _add_common_arguments(parser: argparse.ArgumentParser, *, single_file: bool = False) -> None:
    parser.add_argument(
        "input",
        type=Path,
        help=(
            "Single input file; relative to your current directory. Folders require audio or video."
            if single_file
            else "Input file or non-recursive directory; relative to your current directory."
        ),
    )
    denoise_group = parser.add_mutually_exclusive_group(required=True)
    denoise_group.add_argument(
        "--denoise",
        action="store_true",
        dest="denoise",
        help="Also reduce background noise with DeepFilterNet.",
    )
    denoise_group.add_argument(
        "--no-denoise",
        action="store_false",
        dest="denoise",
        help="Skip DeepFilterNet noise removal; all other audio processing still runs.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="Output directory. Defaults to 1_Edit beside the input file or inside the input directory.",
    )
    parser.add_argument(
        "--delete-source",
        action="store_true",
        help="Delete each source after its enhanced output is finalized (default: keep sources).",
    )
    parser.add_argument(
        "--chain",
        choices=("voice", "classic", "soundcraft"),
        default="voice",
        help=(
            "Processing chain. 'voice' (default) levels first, denoises gently and delivers "
            "at a loudness target. 'classic' is the chain used before 2026-12-05. "
            "'soundcraft' is a still-evaluated alternative that shells out to soundcraft-cli."
        ),
    )
    parser.add_argument(
        "--target-lufs",
        type=float,
        help="Delivery loudness of the voice chain (default -16). For example -14 for a louder platform.",
    )


def _print_results(results: list[ProcessedFile]) -> None:
    for result in results:
        deletion = " (source deleted)" if result.source_deleted else ""
        print(f"enhanced: {result.source} -> {result.output}{deletion}")
    print(f"completed: {len(results)} file(s)")


if __name__ == "__main__":
    raise SystemExit(main())
