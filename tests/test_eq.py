import unittest

import numpy as np

from audio_enhancement.experimental.eq import air_shelf_eq, mud_cut_eq, presence_eq


_SAMPLE_RATE = 48_000


class EqTests(unittest.TestCase):
    def test_mud_cut_attenuates_its_target_frequency(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: mud_cut_eq(samples, _SAMPLE_RATE, frequency_hz=300.0, gain_db=-3.0, q=1.0),
            frequency_hz=300.0,
        )
        self.assertAlmostEqual(measured_gain, -3.0, delta=0.5)

    def test_mud_cut_leaves_a_distant_frequency_unchanged(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: mud_cut_eq(samples, _SAMPLE_RATE, frequency_hz=300.0, gain_db=-3.0, q=1.0),
            frequency_hz=5_000.0,
        )
        self.assertAlmostEqual(measured_gain, 0.0, delta=0.3)

    def test_presence_boosts_its_target_frequency(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: presence_eq(samples, _SAMPLE_RATE, frequency_hz=2_500.0, gain_db=1.5, q=1.0),
            frequency_hz=2_500.0,
        )
        self.assertAlmostEqual(measured_gain, 1.5, delta=0.5)

    def test_presence_leaves_a_distant_frequency_unchanged(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: presence_eq(samples, _SAMPLE_RATE, frequency_hz=2_500.0, gain_db=1.5, q=1.0),
            frequency_hz=100.0,
        )
        self.assertAlmostEqual(measured_gain, 0.0, delta=0.3)

    def test_air_shelf_boosts_well_above_its_corner(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: air_shelf_eq(samples, _SAMPLE_RATE, frequency_hz=9_500.0, gain_db=2.0, slope=1.0),
            frequency_hz=18_000.0,
        )
        self.assertAlmostEqual(measured_gain, 2.0, delta=0.5)

    def test_air_shelf_leaves_well_below_its_corner_unchanged(self) -> None:
        measured_gain = _measured_gain_db(
            lambda samples: air_shelf_eq(samples, _SAMPLE_RATE, frequency_hz=9_500.0, gain_db=2.0, slope=1.0),
            frequency_hz=300.0,
        )
        self.assertAlmostEqual(measured_gain, 0.0, delta=0.3)


def _measured_gain_db(apply_eq, frequency_hz: float) -> float:
    """Feed a steady sine through the EQ stage and measure its settled RMS gain."""

    duration_seconds = 2.0
    times = np.arange(int(_SAMPLE_RATE * duration_seconds), dtype=np.float64) / _SAMPLE_RATE
    tone = np.sin(2.0 * np.pi * frequency_hz * times)

    processed = apply_eq(tone)

    settle_samples = int(_SAMPLE_RATE * 1.0)
    input_rms = float(np.sqrt(np.mean(tone[settle_samples:] ** 2)))
    output_rms = float(np.sqrt(np.mean(processed[settle_samples:] ** 2)))
    return 20.0 * np.log10(output_rms / input_rms)


if __name__ == "__main__":
    unittest.main()
