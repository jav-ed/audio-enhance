"""Optional de-esser: split-band dynamics, not a new compressor. The sibilant band
is split out, ducked with filters.compress_audio (reused, not reimplemented), and
recombined, so everything outside the band passes through untouched.
"""

from __future__ import annotations

import numpy as np
from scipy.signal import butter, sosfilt

from audio_enhancement.errors import EnhancementError
from audio_enhancement.filters import FloatWorkingAudio, compress_audio


def apply_de_esser(
    samples: FloatWorkingAudio,
    sample_rate: int,
    band_low_hz: float = 4000.0,
    band_high_hz: float = 7500.0,
    threshold_db: float = -30.0,
    ratio: float = 6.0,
) -> FloatWorkingAudio:
    """Duck only the 4-7.5 kHz sibilant band (male-voice range, lower than the
    6-9 kHz typical for higher voices). Apply after compression, before presence/air
    EQ, since compression can raise sibilance and a later air boost would re-expose it.
    """

    nyquist = 0.5 * sample_rate
    if not 0.0 < band_low_hz < band_high_hz < nyquist:
        raise EnhancementError(
            f"De-esser band [{band_low_hz}, {band_high_hz}] Hz is invalid for "
            f"sample rate {sample_rate} Hz."
        )

    sos = butter(2, [band_low_hz, band_high_hz], btype="band", fs=sample_rate, output="sos")
    band = np.asarray(sosfilt(sos, samples), dtype=np.float64)
    ducked_band = compress_audio(
        band,
        sample_rate=sample_rate,
        threshold_db=threshold_db,
        ratio=ratio,
        knee_width_db=6.0,
        attack_ms=2.0,
        release_ms=40.0,
    )
    return samples - band + ducked_band
