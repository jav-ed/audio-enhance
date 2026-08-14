from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

from audio_enhancement.batch import run_audio_batch
from audio_enhancement.config import ProcessingConfig
from audio_enhancement.errors import EnhancementError


class AudioBatchTests(unittest.TestCase):
    def test_processes_stereo_float_wav_to_mono_float_wav(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            input_dir = Path(temporary_dir) / "Input"
            input_dir.mkdir()
            source = input_dir / "voice.wav"
            samples = _stereo_sine(sample_rate=48_000, duration_seconds=0.1)
            wavfile.write(source, 48_000, samples)

            results = run_audio_batch(source, ProcessingConfig(denoise=False))

            self.assertEqual(len(results), 1)
            output = input_dir / "1_Edit" / "voice.wav"
            self.assertEqual(results[0].output, output)
            self.assertTrue(source.exists())
            self.assertTrue(output.exists())

            sample_rate, enhanced = wavfile.read(output)
            self.assertEqual(sample_rate, 48_000)
            self.assertEqual(enhanced.dtype, np.float32)
            self.assertEqual(enhanced.ndim, 1)
            self.assertAlmostEqual(float(np.max(np.abs(enhanced))), 10 ** (-1 / 20), places=5)

    def test_deletes_source_only_after_output_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "voice.wav"
            wavfile.write(source, 48_000, _mono_sine(48_000, 0.1))

            results = run_audio_batch(
                source,
                ProcessingConfig(denoise=False, delete_source=True),
            )

            self.assertFalse(source.exists())
            self.assertTrue(results[0].output.exists())
            self.assertTrue(results[0].source_deleted)

    def test_existing_output_fails_before_source_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "voice.wav"
            wavfile.write(source, 48_000, _mono_sine(48_000, 0.1))
            output_dir = source.parent / "1_Edit"
            output_dir.mkdir()
            output = output_dir / source.name
            output.write_bytes(b"existing")

            with self.assertRaisesRegex(EnhancementError, "Output already exists"):
                run_audio_batch(
                    source,
                    ProcessingConfig(denoise=False, delete_source=True),
                )

            self.assertTrue(source.exists())
            self.assertEqual(output.read_bytes(), b"existing")

    def test_rejects_float_wav_above_normalized_range(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "clipped.wav"
            samples = _mono_sine(48_000, 0.1) * np.float32(5.0)
            wavfile.write(source, 48_000, samples)

            with self.assertRaisesRegex(EnhancementError, "exceeds the normalized"):
                run_audio_batch(source, ProcessingConfig(denoise=False))


def _mono_sine(sample_rate: int, duration_seconds: float) -> np.ndarray:
    times = np.arange(int(sample_rate * duration_seconds), dtype=np.float32) / sample_rate
    return (0.25 * np.sin(2 * np.pi * 440 * times)).astype(np.float32)


def _stereo_sine(sample_rate: int, duration_seconds: float) -> np.ndarray:
    mono = _mono_sine(sample_rate, duration_seconds)
    return np.column_stack((mono, mono * np.float32(0.8))).astype(np.float32)


if __name__ == "__main__":
    unittest.main()
