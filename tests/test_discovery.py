from pathlib import Path
import tempfile
import unittest

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.discovery import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS, discover_files


class DiscoveryTests(unittest.TestCase):
    def test_video_folder_excludes_audio_and_nested_videos(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            root = Path(temporary_dir)
            for name in ("a.MP4", "b.mov", "voice.wav", "notes.txt"):
                (root / name).touch()
            nested = root / "Nested"
            nested.mkdir()
            (nested / "hidden.mp4").touch()

            files = discover_files(root, VIDEO_EXTENSIONS)

            self.assertEqual([path.name for path in files], ["a.MP4", "b.mov"])

    def test_discovers_only_immediate_supported_files(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            input_dir = Path(temporary_dir)
            (input_dir / "b.wav").touch()
            (input_dir / "a.WAV").touch()
            (input_dir / "notes.txt").touch()
            nested = input_dir / "Nested"
            nested.mkdir()
            (nested / "hidden.wav").touch()

            files = discover_files(input_dir, AUDIO_EXTENSIONS)

            self.assertEqual([path.name for path in files], ["a.WAV", "b.wav"])

    def test_empty_directory_is_a_descriptive_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            with self.assertRaisesRegex(EnhancementError, "No supported files found"):
                discover_files(Path(temporary_dir), AUDIO_EXTENSIONS)

    def test_unsupported_single_file_is_a_descriptive_error(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_dir:
            source = Path(temporary_dir) / "voice.mp3"
            source.touch()

            with self.assertRaisesRegex(EnhancementError, "Unsupported input extension"):
                discover_files(source, AUDIO_EXTENSIONS)


if __name__ == "__main__":
    unittest.main()
