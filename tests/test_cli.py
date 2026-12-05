from contextlib import redirect_stderr
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from audio_enhancement.batch import ProcessedFile
from audio_enhancement.cli import build_parser, main
from audio_enhancement.errors import EnhancementError


class CliTests(unittest.TestCase):
    @patch("audio_enhancement.cli.run_video_batch", return_value=[])
    @patch("audio_enhancement.cli.run_audio_batch", return_value=[])
    def test_single_file_extension_selects_correct_pipeline(self, audio_batch, video_batch) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            for name, selected, other in (
                ("voice.WAV", audio_batch, video_batch),
                ("video clip.MP4", video_batch, audio_batch),
            ):
                with self.subTest(name=name):
                    source = Path(temporary_dir) / name
                    source.touch()
                    audio_batch.reset_mock()
                    video_batch.reset_mock()

                    exit_code = main([str(source), "--no-denoise", "--output", "./Edited"])

                    self.assertEqual(exit_code, 0)
                    self.assertEqual(selected.call_args.args[0], source)
                    self.assertEqual(selected.call_args.args[1].output_dir, Path("Edited"))
                    self.assertFalse(selected.call_args.args[1].denoise)
                    other.assert_not_called()

    @patch("audio_enhancement.cli.run_video_batch")
    @patch("audio_enhancement.cli.run_audio_batch")
    def test_inferred_mode_rejects_directory_missing_and_unsupported_inputs(
        self, audio_batch, video_batch
    ) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir)
            unsupported = root / "voice.mp3"
            unsupported.touch()
            for source, message in (
                (root, "Directory input requires an explicit media type"),
                (root / "missing.mp4", "Single-file mode requires an existing file"),
                (unsupported, "Unsupported input extension"),
            ):
                with self.subTest(source=source), redirect_stderr(io.StringIO()) as errors:
                    self.assertEqual(main([str(source), "--no-denoise"]), 1)
                    self.assertIn(message, errors.getvalue())
            audio_batch.assert_not_called()
            video_batch.assert_not_called()

    def test_single_file_still_requires_denoise_choice(self) -> None:
        with self.assertRaises(SystemExit) as raised:
            main(["./video.mp4"])
        self.assertEqual(raised.exception.code, 2)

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
    def test_chain_defaults_to_voice_and_accepts_the_others(self, run_audio_batch) -> None:
        run_audio_batch.return_value = []

        exit_code = main(["audio", "recordings", "--no-denoise"])

        self.assertEqual(exit_code, 0)
        self.assertEqual(run_audio_batch.call_args.args[1].chain, "voice")
        self.assertIsNone(run_audio_batch.call_args.args[1].target_lufs)

        for chain in ("classic", "soundcraft"):
            exit_code = main(["audio", "recordings", "--no-denoise", "--chain", chain])
            self.assertEqual(exit_code, 0)
            self.assertEqual(run_audio_batch.call_args.args[1].chain, chain)

        exit_code = main(["audio", "recordings", "--no-denoise", "--target-lufs", "-14"])
        self.assertEqual(run_audio_batch.call_args.args[1].target_lufs, -14.0)

    @patch("audio_enhancement.cli.run_audio_batch")
    def test_expected_failure_returns_nonzero_without_traceback(self, run_audio_batch) -> None:
        run_audio_batch.side_effect = EnhancementError("No supported files found.")

        exit_code = main(["audio", "empty", "--no-denoise"])

        self.assertEqual(exit_code, 1)


if __name__ == "__main__":
    unittest.main()
