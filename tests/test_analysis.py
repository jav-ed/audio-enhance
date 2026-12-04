"""Each test pins a number the listening decisions rely on, against a signal whose answer is known."""

from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

from audio_enhancement.analysis.loudness import loudness_range_lu, true_peak_dbtp
from audio_enhancement.analysis.pauses import pause_floor_db
from audio_enhancement.analysis.report import Goal, Measurement, check_goal
from audio_enhancement.analysis.spectrum import band_balance_db
from audio_enhancement.cli import main


_RATE = 48_000


def _sine(frequency: float, seconds: float, amplitude: float, phase: float = 0.0) -> np.ndarray:
    t = np.arange(int(seconds * _RATE)) / _RATE
    return amplitude * np.sin(2.0 * np.pi * frequency * t + phase)


class AnalysisTests(unittest.TestCase):
    def test_true_peak_finds_the_over_between_samples(self) -> None:
        # A quarter-rate sine at 45 degrees never lands a sample on its crest:
        # sample peak is 0.707 (-3 dB), the real waveform reaches 1.0 (0 dBTP).
        signal = _sine(_RATE / 4, 1.0, 1.0, phase=np.pi / 4)
        self.assertAlmostEqual(20 * np.log10(np.max(np.abs(signal))), -3.0, delta=0.1)
        self.assertAlmostEqual(true_peak_dbtp(signal), 0.0, delta=0.2)

    def test_loudness_range_spans_two_levels_10_db_apart(self) -> None:
        loud = _sine(1000.0, 20.0, 0.5)
        quiet = _sine(1000.0, 20.0, 0.5 * 10 ** (-10 / 20))
        self.assertAlmostEqual(loudness_range_lu(np.concatenate([loud, quiet]), _RATE), 10.0, delta=0.5)

    def test_white_noise_band_balance_equals_bandwidth_ratio(self) -> None:
        # Flat noise has equal power per Hz, so each band sits at 10*log10(width / core width).
        noise = np.random.default_rng(7).standard_normal(_RATE * 10) * 0.1
        bands = band_balance_db(noise, _RATE)
        core_width = 1200.0 - 300.0
        for name, width in {"body": 220.0, "presence": 3000.0, "sibilance": 3000.0, "air": 4000.0}.items():
            with self.subTest(band=name):
                self.assertAlmostEqual(bands[name], 10 * np.log10(width / core_width), delta=0.3)

    def test_pause_floor_measures_pauses_against_speech(self) -> None:
        # Speech-like: 70 % of the time at full level, pauses 40 dB lower.
        speech = _sine(300.0, 7.0, 0.3)
        pause = _sine(300.0, 3.0, 0.3 * 10 ** (-40 / 20))
        self.assertAlmostEqual(pause_floor_db(np.concatenate([speech, pause]), _RATE), -40.0, delta=0.5)

    def test_sibilance_may_rise_only_as_far_as_presence(self) -> None:
        reference = _measurement(presence=-19.0, sibilance=-20.0)
        brighter = _measurement(presence=-15.0, sibilance=-17.0)  # +4 presence, +3 sibilance
        harsh = _measurement(presence=-19.0, sibilance=-17.0)  # sibilance up, presence flat

        def passed(measurement: Measurement) -> dict[str, bool]:
            return {check.criterion: check.passed for check in check_goal(measurement, reference, Goal())}

        self.assertTrue(passed(brighter)["3b"])
        self.assertFalse(passed(harsh)["3b"])
        self.assertNotIn("3b", {check.criterion for check in check_goal(harsh, None, Goal())})

    def test_cli_reports_a_hot_float_wav_at_its_real_level(self) -> None:
        # Processing fits hot input to full scale; analysis must not, or +4 dBTP originals look safe.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "hot.wav"
            wavfile.write(path, _RATE, _sine(1000.0, 6.0, 1.45).astype(np.float32))
            output = io.StringIO()
            with redirect_stdout(output):
                exit_code = main(["analyze", str(path), "--json"])

        self.assertEqual(exit_code, 0)
        measurement = json.loads(output.getvalue())["files"][str(path)]["measurement"]
        self.assertAlmostEqual(measurement["true_peak_dbtp"], 20 * np.log10(1.45), delta=0.1)


def _measurement(presence: float, sibilance: float) -> Measurement:
    return Measurement(
        lufs=-16.0, true_peak_dbtp=-1.5, loudness_range_lu=4.0, pause_floor_db=-50.0,
        bands_db={"body": 5.0, "presence": presence, "sibilance": sibilance, "air": -21.0},
    )


if __name__ == "__main__":
    unittest.main()
