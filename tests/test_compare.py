"""Pins the comparison contract: fair listening level, drawing data that matches the meter, safe output folders."""

import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
import pyloudnorm as pyln
from scipy.io import wavfile

from audio_enhancement.analysis.report import Goal
from audio_enhancement.compare.build import MARKER, Version, build_comparison
from audio_enhancement.compare.visuals import loudness_curve, waveform_envelope
from audio_enhancement.errors import EnhancementError


_RATE = 48_000


def _sine(amplitude: float, seconds: float = 6.0) -> np.ndarray:
    return amplitude * np.sin(2.0 * np.pi * 1000.0 * np.arange(int(seconds * _RATE)) / _RATE)


class CompareTests(unittest.TestCase):
    def test_drawing_data_agrees_with_the_meter(self) -> None:
        # A steady tone: every momentary value equals its integrated loudness, and the
        # envelope spans exactly its amplitude. A drift here would make the picture lie.
        tone = _sine(0.25)
        integrated = pyln.Meter(_RATE).integrated_loudness(tone)
        curve = np.array(loudness_curve(tone, _RATE, points=200))
        lows, highs = waveform_envelope(tone, points=200)

        self.assertLess(np.max(np.abs(curve[2:-2] - integrated)), 0.3)
        self.assertAlmostEqual(max(highs), 0.25, delta=0.001)
        self.assertAlmostEqual(min(lows), -0.25, delta=0.001)

    def test_every_copy_plays_at_one_level_and_none_clips(self) -> None:
        # A quiet tone with one loud click: at -20 LUFS its click would pass -1 dBTP, so
        # the shared level must drop for every copy, not just for this one.
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            quiet, spiky = folder / "quiet.wav", folder / "spiky.wav"
            click = _sine(0.02)
            click[_RATE] = 0.9
            wavfile.write(quiet, _RATE, _sine(0.05).astype(np.float32))
            wavfile.write(spiky, _RATE, click.astype(np.float32))

            page = build_comparison([Version(spiky, "spiky")], Version(quiet, "quiet"), folder / "Page",
                                    "Test", Goal(), replace=False)
            data = json.loads((folder / "Page" / MARKER).read_text())
            levels = []
            for entry in data["entries"]:
                rate, copy = wavfile.read(folder / "Page" / entry["file"])
                samples = copy.astype(np.float64) / 32767.0
                levels.append(pyln.Meter(rate).integrated_loudness(samples))
                self.assertLessEqual(np.max(np.abs(samples)), 10 ** (-1 / 20) + 0.01)

            self.assertLess(data["listen_lufs"], -20.0)
            self.assertAlmostEqual(levels[0], levels[1], delta=0.1)
            self.assertIn('"name":"quiet"', page.read_text())

    def test_output_folder_is_never_clobbered(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            a, b = folder / "a.wav", folder / "b.wav"
            wavfile.write(a, _RATE, _sine(0.1).astype(np.float32))
            wavfile.write(b, _RATE, _sine(0.2).astype(np.float32))
            versions = [Version(a, "a"), Version(b, "b")]
            foreign = folder / "Foreign"
            foreign.mkdir()
            (foreign / "keep.txt").write_text("not ours")

            with self.assertRaisesRegex(EnhancementError, "no comparison.json"):
                build_comparison(versions, None, foreign, "Test", Goal(), replace=True)
            build_comparison(versions, None, folder / "Page", "Test", Goal(), replace=False)
            with self.assertRaisesRegex(EnhancementError, "--replace"):
                build_comparison(versions, None, folder / "Page", "Test", Goal(), replace=False)
            build_comparison(versions, None, folder / "Page", "Test", Goal(), replace=True)
            self.assertTrue((foreign / "keep.txt").exists())


if __name__ == "__main__":
    unittest.main()
