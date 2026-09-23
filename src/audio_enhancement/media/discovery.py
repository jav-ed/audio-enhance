"""Strict file discovery and output-path preflight."""

from pathlib import Path
from typing import Collection, Literal

from audio_enhancement.errors import EnhancementError


AUDIO_EXTENSIONS = frozenset({".wav"})
VIDEO_EXTENSIONS = frozenset({".avi", ".flv", ".mkv", ".mov", ".mp4", ".wmv"})


def detect_file_media_type(input_path: Path) -> Literal["audio", "video"]:
    resolved_input = input_path.expanduser().resolve()
    if resolved_input.is_dir():
        raise EnhancementError(
            f"Directory input requires an explicit media type: '{resolved_input}'. "
            "Use 'audio-enhance audio DIRECTORY' for WAV files or "
            "'audio-enhance video DIRECTORY' for videos, with --denoise or --no-denoise. "
            "Subdirectories are not scanned."
        )
    if not resolved_input.is_file():
        raise EnhancementError(
            f"Single-file mode requires an existing file: '{resolved_input}'."
        )

    _require_supported_extension(resolved_input, AUDIO_EXTENSIONS | VIDEO_EXTENSIONS)
    return "audio" if resolved_input.suffix.lower() in AUDIO_EXTENSIONS else "video"


def discover_files(input_path: Path, extensions: Collection[str]) -> list[Path]:
    resolved_input = input_path.expanduser().resolve()
    if not resolved_input.exists():
        raise EnhancementError(f"Input path does not exist: {resolved_input}")

    if resolved_input.is_file():
        _require_supported_extension(resolved_input, extensions)
        return [resolved_input]

    if not resolved_input.is_dir():
        raise EnhancementError(f"Input path is neither a file nor directory: {resolved_input}")

    files = sorted(
        path
        for path in resolved_input.iterdir()
        if path.is_file() and path.suffix.lower() in extensions
    )
    if not files:
        accepted = ", ".join(sorted(extensions))
        raise EnhancementError(
            f"No supported files found directly inside '{resolved_input}'. "
            f"Accepted extensions: {accepted}. Subdirectories are not scanned."
        )

    return files


def resolve_output_dir(input_path: Path, configured_output: Path | None) -> Path:
    resolved_input = input_path.expanduser().resolve()
    if configured_output is not None:
        return configured_output.expanduser().resolve()

    input_dir = resolved_input if resolved_input.is_dir() else resolved_input.parent
    return input_dir / "1_Edit"


def require_free_outputs(sources: list[Path], outputs: list[Path]) -> None:
    if len(sources) != len(outputs):
        raise EnhancementError(
            "Internal output planning error: source and output counts do not match."
        )

    duplicates = {path for path in outputs if outputs.count(path) > 1}
    if duplicates:
        rendered = ", ".join(str(path) for path in sorted(duplicates))
        raise EnhancementError(f"Multiple sources resolve to the same output path: {rendered}")

    source_set = {path.resolve() for path in sources}
    for output in outputs:
        if output.resolve() in source_set:
            raise EnhancementError(
                f"Output path would overwrite a source file: {output}. "
                "Choose a separate output directory."
            )
        if output.exists():
            raise EnhancementError(
                f"Output already exists: {output}. Move it or choose another output directory."
            )


def _require_supported_extension(path: Path, extensions: Collection[str]) -> None:
    if path.suffix.lower() in extensions:
        return

    accepted = ", ".join(sorted(extensions))
    raise EnhancementError(
        f"Unsupported input extension '{path.suffix}' for '{path}'. Accepted: {accepted}."
    )
