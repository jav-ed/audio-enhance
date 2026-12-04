"""How far the pauses between phrases sit below the speech."""

from __future__ import annotations

import numpy as np

from audio_enhancement.analysis.source import Signal
from audio_enhancement.errors import EnhancementError


_WINDOW_SECONDS = 0.4
_HOP_SECONDS = 0.1
# The quietest 5 % of windows stand for the pauses, the median for the speech.
_PAUSE_PERCENTILE = 5.0
_MINIMUM_WINDOWS = 20


def pause_floor_db(samples: Signal, sample_rate: int) -> float:
    """Pause level minus speech level in dB; more negative means cleaner pauses."""

    window = int(_WINDOW_SECONDS * sample_rate)
    hop = int(_HOP_SECONDS * sample_rate)
    starts = range(0, len(samples) - window + 1, hop)
    if len(starts) < _MINIMUM_WINDOWS:
        raise EnhancementError(
            f"Could not measure the pause floor: {len(samples) / sample_rate:.1f} s of audio "
            f"gives {len(starts)} windows, at least {_MINIMUM_WINDOWS} are needed."
        )

    rms_db = 20.0 * np.log10(
        np.array([np.sqrt(np.mean(samples[start:start + window] ** 2)) for start in starts]) + 1e-12
    )
    return float(np.percentile(rms_db, _PAUSE_PERCENTILE) - np.median(rms_db))
