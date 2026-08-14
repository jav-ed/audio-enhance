"""Compatibility entrypoint for running the CLI without installing it."""

from pathlib import Path
import sys


# The installed `audio-enhance` command resolves the package normally. This
# compatibility path exists only for `python main.py` during migration.
source_dir = Path(__file__).resolve().parent / "src"
sys.path.insert(0, str(source_dir))

from audio_enhancement.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
