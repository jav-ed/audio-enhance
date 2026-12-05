import unittest

import numpy as np
from scipy.signal import resample_poly

from audio_enhancement.stages.true_peak import oversampled_peaks, true_peak_db, true_peak_limit


class TruePeakTests(unittest.TestCase):
    # A quarter-rate sine sampled at 45 degrees: every sample sits 3 dB under the
    # real peak, so a sample-peak limiter would pass it untouched.
    def test_limits_an_inter_sample_over_to_the_ceiling(self) -> None:
        sample_rate = 48_000
        times = np.arange(sample_rate)
        samples = np.sin(np.pi / 2 * times + np.pi / 4) * 0.95
        self.assertGreater(true_peak_db(samples), -1.0)

        limited = true_peak_limit(samples, sample_rate, ceiling_dbtp=-1.0)

        self.assertLessEqual(true_peak_db(limited), -1.0)
        self.assertGreater(true_peak_db(limited), -1.2)

    # Long videos are measured in chunks; the chunk edges must not change a value.
    def test_chunked_peaks_equal_one_pass(self) -> None:
        samples = np.random.default_rng(1).normal(0.0, 0.2, (1 << 18) * 2 + 1234)
        single = np.abs(resample_poly(samples, 4, 1)).reshape(-1, 4).max(axis=1)

        np.testing.assert_allclose(oversampled_peaks(samples), single, rtol=0, atol=1e-12)


if __name__ == "__main__":
    unittest.main()
