import dataclasses
import unittest

import numpy as np

from audio_enhancement.experimental.chain import (
    ExperimentalOptions,
    apply_experimental_chain,
    make_experimental_chain,
)
from audio_enhancement.filters import apply_filter_chain


_SAMPLE_RATE = 48_000
_BOOLEAN_FLAGS = [
    field.name
    for field in dataclasses.fields(ExperimentalOptions)
    if field.type == "bool"
]


class ExperimentalChainTests(unittest.TestCase):
    def test_all_flags_off_reproduces_apply_filter_chain_exactly(self) -> None:
        samples = _speech_like_signal()

        baseline = apply_filter_chain(samples, _SAMPLE_RATE)
        experimental = apply_experimental_chain(samples, _SAMPLE_RATE, ExperimentalOptions())

        np.testing.assert_array_equal(experimental, baseline)

    def test_each_flag_individually_changes_the_output(self) -> None:
        samples = _speech_like_signal()
        baseline = apply_experimental_chain(samples, _SAMPLE_RATE, ExperimentalOptions())

        for flag in _BOOLEAN_FLAGS:
            options = dataclasses.replace(ExperimentalOptions(), **{flag: True})
            with self.subTest(flag=flag):
                result = apply_experimental_chain(samples, _SAMPLE_RATE, options)
                self.assertFalse(
                    np.allclose(result, baseline, atol=1e-6),
                    f"Enabling {flag!r} did not change the output; wiring is dead.",
                )

    def test_loudness_normalize_boost_never_exceeds_the_safety_ceiling(self) -> None:
        quiet = _speech_like_signal(amplitude=0.05)
        options = ExperimentalOptions(loudness_normalize=True, loudness_target_lufs=-10.0)

        result = apply_experimental_chain(quiet, _SAMPLE_RATE, options)

        self.assertLessEqual(float(np.max(np.abs(result))), 10.0 ** (-1.0 / 20.0) + 1e-4)

    def test_make_experimental_chain_matches_the_filter_chain_protocol(self) -> None:
        samples = _speech_like_signal()
        chain = make_experimental_chain(ExperimentalOptions(mud_cut_eq=True))

        result = chain(samples, _SAMPLE_RATE)

        expected = apply_experimental_chain(samples, _SAMPLE_RATE, ExperimentalOptions(mud_cut_eq=True))
        np.testing.assert_array_equal(result, expected)


def _speech_like_signal(amplitude: float = 0.3, duration_seconds: float = 3.0) -> np.ndarray:
    times = np.arange(int(_SAMPLE_RATE * duration_seconds), dtype=np.float32) / _SAMPLE_RATE
    # A few harmonics stand in for a real voice: a fundamental plus formant-ish
    # overtones, so EQ/de-ess/compression stages all have something to act on.
    signal = (
        np.sin(2 * np.pi * 120 * times)
        + 0.5 * np.sin(2 * np.pi * 800 * times)
        + 0.3 * np.sin(2 * np.pi * 2_200 * times)
        + 0.2 * np.sin(2 * np.pi * 6_000 * times)
    )
    return (amplitude * signal / np.max(np.abs(signal))).astype(np.float32)


if __name__ == "__main__":
    unittest.main()
