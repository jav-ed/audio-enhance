import unittest

import numpy as np

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.audio import AudioBuffer
from audio_enhancement.pipeline import EnhancementPipeline


class RecordingDenoiser:
    def __init__(self) -> None:
        self.call_count = 0

    def process(self, audio: AudioBuffer) -> AudioBuffer:
        self.call_count += 1
        return AudioBuffer(audio.samples * np.float32(0.8), audio.sample_rate)


class PipelineTests(unittest.TestCase):
    def test_reuses_supplied_denoiser_and_preserves_sample_rate(self) -> None:
        denoiser = RecordingDenoiser()
        pipeline = EnhancementPipeline(denoise=True, denoiser=denoiser)
        audio = AudioBuffer(_stereo_sine(), 48_000)

        first = pipeline.process(audio)
        second = pipeline.process(audio)

        self.assertEqual(denoiser.call_count, 2)
        self.assertEqual(first.sample_rate, 48_000)
        self.assertEqual(first.samples.ndim, 1)
        np.testing.assert_allclose(first.samples, second.samples)

    def test_rejects_contradictory_denoiser_configuration(self) -> None:
        with self.assertRaisesRegex(EnhancementError, "contradictory"):
            EnhancementPipeline(denoise=False, denoiser=RecordingDenoiser())

    def test_reuses_supplied_filter_chain_instead_of_the_default(self) -> None:
        calls: list[tuple[int, int]] = []

        def recording_chain(samples: np.ndarray, sample_rate: int) -> np.ndarray:
            calls.append((samples.size, sample_rate))
            return samples

        pipeline = EnhancementPipeline(denoise=False, filter_chain=recording_chain)
        audio = AudioBuffer(_stereo_sine(), 48_000)

        pipeline.process(audio)

        self.assertEqual(calls, [(4_800, 48_000)])


def _stereo_sine() -> np.ndarray:
    times = np.arange(4_800, dtype=np.float32) / 48_000
    mono = (0.2 * np.sin(2 * np.pi * 220 * times)).astype(np.float32)
    return np.column_stack((mono, mono)).astype(np.float32)


if __name__ == "__main__":
    unittest.main()
