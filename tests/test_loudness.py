import unittest

import numpy as np
import pyloudnorm as pyln

from audio_enhancement.errors import EnhancementError
from audio_enhancement.experimental.loudness import normalize_loudness
from audio_enhancement.filters import FloatWorkingAudio


_SAMPLE_RATE = 48_000


class LoudnessTests(unittest.TestCase):
    def test_normalizes_to_the_target_within_tolerance(self) -> None:
        tone = _tone(amplitude=0.1, duration_seconds=3.0)
        meter = pyln.Meter(_SAMPLE_RATE)

        normalized = normalize_loudness(tone, _SAMPLE_RATE, target_lufs=-16.0)

        self.assertAlmostEqual(meter.integrated_loudness(normalized), -16.0, delta=0.1)

    def test_a_boost_and_a_cut_both_land_on_target(self) -> None:
        meter = pyln.Meter(_SAMPLE_RATE)
        quiet = _tone(amplitude=0.02, duration_seconds=3.0)
        loud = _tone(amplitude=0.4, duration_seconds=3.0)

        boosted = normalize_loudness(quiet, _SAMPLE_RATE, target_lufs=-18.0)
        cut = normalize_loudness(loud, _SAMPLE_RATE, target_lufs=-18.0)

        self.assertAlmostEqual(meter.integrated_loudness(boosted), -18.0, delta=0.1)
        self.assertAlmostEqual(meter.integrated_loudness(cut), -18.0, delta=0.1)

    def test_silence_hard_errors_instead_of_returning_a_bogus_gain(self) -> None:
        silence = np.zeros(_SAMPLE_RATE * 2, dtype=np.float64)
        with self.assertRaisesRegex(EnhancementError, "loudness"):
            normalize_loudness(silence, _SAMPLE_RATE, target_lufs=-16.0)

    def test_too_short_audio_hard_errors(self) -> None:
        too_short = _tone(amplitude=0.1, duration_seconds=0.1)
        with self.assertRaisesRegex(EnhancementError, "loudness"):
            normalize_loudness(too_short, _SAMPLE_RATE, target_lufs=-16.0)


def _tone(amplitude: float, duration_seconds: float, frequency_hz: float = 440.0) -> FloatWorkingAudio:
    times = np.arange(int(_SAMPLE_RATE * duration_seconds), dtype=np.float64) / _SAMPLE_RATE
    tone = amplitude * np.sin(2.0 * np.pi * frequency_hz * times)
    return np.asarray(tone, dtype=np.float64)


if __name__ == "__main__":
    unittest.main()
