"""Batch orchestration for audio and video sources."""

from dataclasses import dataclass
from pathlib import Path

from audio_enhancement.config import ProcessingConfig
from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.audio import read_wav, write_wav
from audio_enhancement.media.discovery import (
    AUDIO_EXTENSIONS,
    VIDEO_EXTENSIONS,
    discover_files,
    require_free_outputs,
    resolve_output_dir,
)
from audio_enhancement.media.video import (
    VideoContext,
    probe_video,
    read_video_audio,
    write_video,
)
from audio_enhancement.pipeline import EnhancementPipeline
from audio_enhancement.soundcraft import apply_soundcraft_chain


@dataclass(frozen=True, slots=True)
class ProcessedFile:
    source: Path
    output: Path
    source_deleted: bool


def run_audio_batch(input_path: Path, config: ProcessingConfig) -> list[ProcessedFile]:
    sources = discover_files(input_path, AUDIO_EXTENSIONS)
    output_dir = resolve_output_dir(input_path, config.output_dir)
    outputs = [output_dir / f"{source.stem}.wav" for source in sources]
    require_free_outputs(sources, outputs)

    pipeline = EnhancementPipeline(config.denoise, filter_chain=_filter_chain_for(config))
    results: list[ProcessedFile] = []
    for source, output in zip(sources, outputs, strict=True):
        enhanced = pipeline.process(read_wav(source))
        write_wav(output, enhanced)
        deleted = _delete_source_after_success(source, output, config.delete_source)
        results.append(ProcessedFile(source, output, deleted))

    return results


def run_video_batch(input_path: Path, config: ProcessingConfig) -> list[ProcessedFile]:
    sources = discover_files(input_path, VIDEO_EXTENSIONS)
    output_dir = resolve_output_dir(input_path, config.output_dir)

    # Probe the whole batch before processing. This catches unsupported media and
    # output collisions before any long-running enhancement produces partial work.
    contexts = [probe_video(source) for source in sources]
    outputs = [
        output_dir / f"{context.source_path.stem}{context.output_suffix}"
        for context in contexts
    ]
    require_free_outputs(sources, outputs)

    pipeline = EnhancementPipeline(config.denoise, filter_chain=_filter_chain_for(config))
    results: list[ProcessedFile] = []
    for context, output in zip(contexts, outputs, strict=True):
        enhanced = pipeline.process(read_video_audio(context))
        write_video(output, context, enhanced)
        deleted = _delete_source_after_success(
            context.source_path,
            output,
            config.delete_source,
        )
        results.append(ProcessedFile(context.source_path, output, deleted))

    return results


def _filter_chain_for(config: ProcessingConfig):
    # None keeps EnhancementPipeline's own default (filters.py); only an explicit
    # opt-in swaps in the secondary, still-evaluated soundcraft-cli backend.
    return apply_soundcraft_chain if config.filter_backend == "soundcraft" else None


def _delete_source_after_success(source: Path, output: Path, delete_source: bool) -> bool:
    if not delete_source:
        return False

    # Deletion is intentionally outside every media writer. Only an atomically
    # finalized output grants the batch runner permission to remove the source.
    try:
        source.unlink()
    except OSError as error:
        raise EnhancementError(
            f"Enhanced output was written to '{output}', but source deletion failed "
            f"for '{source}': {error}"
        ) from error
    return True
