"""Media-independent speech enhancement pipeline."""

from audio_enhancement.denoise import DeepFilterDenoiser, Denoiser
from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import apply_filter_chain
from audio_enhancement.media.audio import AudioBuffer


class EnhancementPipeline:
    """Convert to mono, optionally denoise, then apply the shared DSP chain."""

    def __init__(self, denoise: bool, denoiser: Denoiser | None = None) -> None:
        if not denoise and denoiser is not None:
            raise EnhancementError(
                "A denoiser was supplied while denoising is disabled; "
                "configuration is contradictory."
            )

        self._denoiser = denoiser if denoise else None
        if denoise and self._denoiser is None:
            self._denoiser = DeepFilterDenoiser()

    def process(self, audio: AudioBuffer) -> AudioBuffer:
        processed = audio.to_mono()
        if self._denoiser is not None:
            processed = self._denoiser.process(processed).to_mono()

        samples = apply_filter_chain(processed.samples, processed.sample_rate)
        return AudioBuffer(samples, processed.sample_rate)
