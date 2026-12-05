from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

from audio_enhancement.analysis.loudness import integrated_lufs
from audio_enhancement.batch import build_pipeline, run_audio_batch
from audio_enhancement.config import ProcessingConfig
from audio_enhancement.errors import EnhancementError
from audio_enhancement.stages.true_peak import true_peak_db


class AudioBatchTests(unittest.TestCase):
    def test_processes_stereo_float_wav_to_mono_float_wav(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            input_dir = Path(temporary_dir) / "Input"
            input_dir.mkdir()
            source = input_dir / "voice.wav"
            samples = _stereo_sine(sample_rate=48_000, duration_seconds=1.0)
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
            # The default voice chain delivers at -16 LUFS under a -1 dBTP ceiling.
            self.assertAlmostEqual(integrated_lufs(enhanced.astype(np.float64), 48_000), -16.0, delta=0.2)
            self.assertLessEqual(true_peak_db(enhanced.astype(np.float64)), -1.0)

    def test_deletes_source_only_after_output_exists(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "voice.wav"
            wavfile.write(source, 48_000, _mono_sine(48_000, 1.0))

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
            wavfile.write(source, 48_000, _mono_sine(48_000, 1.0))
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

    # A hot float recording (AAC decodes like this) is valid input, not clipping.
    def test_accepts_hot_float_wav_above_full_scale(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "hot.wav"
            samples = _mono_sine(48_000, 1.0) * np.float32(5.8)  # peak 1.45, +3.2 dBFS
            wavfile.write(source, 48_000, samples)

            run_audio_batch(source, ProcessingConfig(denoise=False))

            _, output = wavfile.read(Path(temporary_dir) / "1_Edit" / "hot.wav")
            self.assertLessEqual(float(np.max(np.abs(output))), 1.0)

    # Values far beyond any recording mean mis-encoded data: still a hard error.
    def test_rejects_implausible_float_wav_peak(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "garbage.wav"
            samples = _mono_sine(48_000, 1.0) * np.float32(400.0)  # peak 100
            wavfile.write(source, 48_000, samples)

            with self.assertRaisesRegex(EnhancementError, "likely mis-encoded"):
                run_audio_batch(source, ProcessingConfig(denoise=False))


    # A silently ignored loudness target would deliver at the wrong level.
    def test_target_lufs_with_a_non_voice_chain_fails(self) -> None:
        with self.assertRaisesRegex(EnhancementError, "only applies to the voice chain"):
            build_pipeline(ProcessingConfig(denoise=False, chain="classic", target_lufs=-14.0))

def _mono_sine(sample_rate: int, duration_seconds: float) -> np.ndarray:
    times = np.arange(int(sample_rate * duration_seconds), dtype=np.float32) / sample_rate
    return (0.25 * np.sin(2 * np.pi * 440 * times)).astype(np.float32)


def _stereo_sine(sample_rate: int, duration_seconds: float) -> np.ndarray:
    mono = _mono_sine(sample_rate, duration_seconds)
    return np.column_stack((mono, mono * np.float32(0.8))).astype(np.float32)


if __name__ == "__main__":
    unittest.main()
