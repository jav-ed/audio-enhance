from pathlib import Path
import unittest
from unittest.mock import patch

from audio_enhancement.batch import ProcessedFile
from audio_enhancement.cli import build_parser, main
from audio_enhancement.errors import EnhancementError


class CliTests(unittest.TestCase):
    def test_requires_explicit_denoise_choice(self) -> None:
        parser = build_parser()

        with self.assertRaises(SystemExit) as raised:
            parser.parse_args(["audio", "recordings"])

        self.assertEqual(raised.exception.code, 2)

    @patch("audio_enhancement.cli.run_audio_batch")
    def test_routes_audio_subcommand(self, run_audio_batch) -> None:
        result = ProcessedFile(
            Path("recordings/voice.wav"),
            Path("recordings/1_Edit/voice.wav"),
            False,
        )
        run_audio_batch.return_value = [result]

        exit_code = main(["audio", "recordings", "--denoise"])

        self.assertEqual(exit_code, 0)
        config = run_audio_batch.call_args.args[1]
        self.assertTrue(config.denoise)
        self.assertFalse(config.delete_source)

    @patch("audio_enhancement.cli.run_video_batch")
    def test_delete_source_requires_explicit_flag(self, run_video_batch) -> None:
        run_video_batch.return_value = []

        exit_code = main(
            ["video", "videos", "--no-denoise", "--delete-source"]
        )

        self.assertEqual(exit_code, 0)
        config = run_video_batch.call_args.args[1]
        self.assertFalse(config.denoise)
        self.assertTrue(config.delete_source)

    @patch("audio_enhancement.cli.run_audio_batch")
    def test_expected_failure_returns_nonzero_without_traceback(self, run_audio_batch) -> None:
        run_audio_batch.side_effect = EnhancementError("No supported files found.")

        exit_code = main(["audio", "empty", "--no-denoise"])

        self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
