import unittest

import numpy as np

from audio_enhancement.errors import EnhancementError
from audio_enhancement.experimental.de_esser import apply_de_esser
from audio_enhancement.filters import FloatWorkingAudio


_SAMPLE_RATE = 48_000


class DeEsserTests(unittest.TestCase):
    def test_leaves_a_tone_outside_the_band_unchanged(self) -> None:
        tone = _tone(200.0, amplitude=0.3)
        processed = apply_de_esser(tone, _SAMPLE_RATE)
        self.assertAlmostEqual(_measured_gain_db(tone, processed), 0.0, delta=0.2)

    def test_passes_a_quiet_in_band_tone_through_unchanged(self) -> None:
        tone = _tone(6_000.0, amplitude=0.01)  # well below the -30 dBFS default threshold
        processed = apply_de_esser(tone, _SAMPLE_RATE)
        self.assertAlmostEqual(_measured_gain_db(tone, processed), 0.0, delta=0.3)

    def test_ducks_a_loud_sibilant_tone_above_threshold(self) -> None:
        tone = _tone(6_000.0, amplitude=0.5)  # well above the -30 dBFS default threshold
        processed = apply_de_esser(tone, _SAMPLE_RATE)
        self.assertLess(_measured_gain_db(tone, processed), -3.0)

    def test_ducks_sibilance_without_touching_the_voice_body_in_a_mixed_signal(self) -> None:
        body = _tone(200.0, amplitude=0.2)
        sibilance = _tone(6_000.0, amplitude=0.5)
        mixed = body + sibilance

        processed = apply_de_esser(mixed, _SAMPLE_RATE)

        settle = int(_SAMPLE_RATE * 1.0)
        body_spectrum_gain = _goertzel_db(processed[settle:], 200.0) - _goertzel_db(mixed[settle:], 200.0)
        sibilance_spectrum_gain = _goertzel_db(processed[settle:], 6_000.0) - _goertzel_db(mixed[settle:], 6_000.0)
        self.assertAlmostEqual(body_spectrum_gain, 0.0, delta=0.3)
        self.assertLess(sibilance_spectrum_gain, -3.0)

    def test_rejects_an_invalid_band(self) -> None:
        tone = _tone(200.0, amplitude=0.3)
        with self.assertRaisesRegex(EnhancementError, "band"):
            apply_de_esser(tone, _SAMPLE_RATE, band_low_hz=8_000.0, band_high_hz=4_000.0)


def _tone(frequency_hz: float, amplitude: float, duration_seconds: float = 2.0) -> FloatWorkingAudio:
    times = np.arange(int(_SAMPLE_RATE * duration_seconds), dtype=np.float64) / _SAMPLE_RATE
    tone = amplitude * np.sin(2.0 * np.pi * frequency_hz * times)
    return np.asarray(tone, dtype=np.float64)


def _measured_gain_db(before: FloatWorkingAudio, after: FloatWorkingAudio) -> float:
    settle = int(_SAMPLE_RATE * 1.0)
    before_rms = float(np.sqrt(np.mean(before[settle:] ** 2)))
    after_rms = float(np.sqrt(np.mean(after[settle:] ** 2)))
    return 20.0 * np.log10(after_rms / before_rms)


def _goertzel_db(samples: FloatWorkingAudio, frequency_hz: float) -> float:
    """Single-bin DFT magnitude at frequency_hz, in dB, for a mixed-content signal."""

    times = np.arange(samples.size, dtype=np.float64) / _SAMPLE_RATE
    basis = np.exp(-2j * np.pi * frequency_hz * times)
    magnitude = np.abs(np.sum(samples * basis)) / samples.size
    return 20.0 * np.log10(magnitude)


if __name__ == "__main__":
    unittest.main()
