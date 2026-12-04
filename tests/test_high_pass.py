import unittest

import numpy as np

from audio_enhancement.filters import high_pass_filter


SAMPLE_RATE = 48_000


def _gain_db(frequency_hz: float) -> float:
    seconds = np.arange(SAMPLE_RATE) / SAMPLE_RATE
    tone = np.sin(2.0 * np.pi * frequency_hz * seconds)
    filtered = high_pass_filter(tone, cutoff_hz=80.0, sample_rate=SAMPLE_RATE)
    # Skip the first half second so the filter's start-up transient is not measured.
    settled = slice(SAMPLE_RATE // 2, None)
    return float(20.0 * np.log10(np.std(filtered[settled]) / np.std(tone[settled])))


class HighPassResponseTests(unittest.TestCase):
    # Guards the cutoff contract: the former cheby2 design called "80 Hz" was
    # really -60 dB at 80 Hz and -12 dB at 150 Hz, which nothing caught.
    def test_80_hz_cut_keeps_the_voice_and_removes_rumble(self) -> None:
        self.assertAlmostEqual(_gain_db(80.0), -3.0, delta=0.3)
        self.assertGreater(_gain_db(150.0), -0.5)
        self.assertLess(_gain_db(40.0), -20.0)


if __name__ == "__main__":
    unittest.main()
