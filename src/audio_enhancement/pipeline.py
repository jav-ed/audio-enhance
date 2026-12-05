"""Media-independent speech enhancement pipeline."""

from audio_enhancement.denoise import DeepFilterDenoiser, Denoiser
from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import FilterChain, apply_filter_chain
from audio_enhancement.media.audio import AudioBuffer


class EnhancementPipeline:
    """Convert to mono, optionally prepare, optionally denoise, then apply the DSP chain."""

    def __init__(
        self,
        denoise: bool,
        denoiser: Denoiser | None = None,
        filter_chain: FilterChain | None = None,
        pre_denoise: FilterChain | None = None,
    ) -> None:
        if not denoise and denoiser is not None:
            raise EnhancementError(
                "A denoiser was supplied while denoising is disabled; "
                "configuration is contradictory."
            )

        self._denoiser = denoiser if denoise else None
        if denoise and self._denoiser is None:
            self._denoiser = DeepFilterDenoiser()
        # Defaults to the hand-rolled chain; batch.py injects a secondary backend
        # (e.g. soundcraft.py) only when the operator opts in, so every existing
        # caller keeps today's behavior unchanged.
        self._filter_chain: FilterChain = filter_chain if filter_chain is not None else apply_filter_chain
        # Runs before the denoiser; the voice chain uses it to set one working level
        # first, so the denoiser and every threshold after it see the same input level.
        self._pre_denoise = pre_denoise

    def process(self, audio: AudioBuffer) -> AudioBuffer:
        processed = audio.to_mono()
        if self._pre_denoise is not None:
            prepared = self._pre_denoise(processed.samples, processed.sample_rate)
            processed = AudioBuffer(prepared, processed.sample_rate)
        if self._denoiser is not None:
            processed = self._denoiser.process(processed).to_mono()

        samples = self._filter_chain(processed.samples, processed.sample_rate)
        return AudioBuffer(samples, processed.sample_rate)
