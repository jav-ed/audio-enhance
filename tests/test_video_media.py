from pathlib import Path
import unittest
from unittest.mock import patch

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.video import probe_video


class VideoMediaTests(unittest.TestCase):
    @patch("audio_enhancement.media.video._require_command")
    @patch("audio_enhancement.media.video._run_json_command")
    def test_probe_requires_explicit_frame_rate_mode(self, run_json, _require_command) -> None:
        run_json.side_effect = [
            {
                "streams": [
                    {"codec_type": "video", "codec_name": "h264"},
                    {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2, "bit_rate": "256000"},
                ]
            },
            {"media": {"track": [{"@type": "Video"}]}},
        ]

        with self.assertRaisesRegex(EnhancementError, "frame-rate mode"):
            probe_video(Path("recording.mp4"))

    @patch("audio_enhancement.media.video._require_command")
    @patch("audio_enhancement.media.video._run_json_command")
    def test_vfr_probe_selects_mkv_output(self, run_json, _require_command) -> None:
        run_json.side_effect = [
            {
                "streams": [
                    {"codec_type": "video", "codec_name": "h264"},
                    {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2, "bit_rate": "256000"},
                ]
            },
            {"media": {"track": [{"@type": "Video", "FrameRate_Mode": "VFR"}]}},
        ]

        context = probe_video(Path("recording.mp4"))

        self.assertEqual(context.output_suffix, ".mkv")
        self.assertEqual(context.audio_codec, "aac")
        self.assertEqual(context.sample_rate, 48_000)


if __name__ == "__main__":
    unittest.main()
