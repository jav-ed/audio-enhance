"""Lazy DeepFilterNet adapter with sample-rate round trips."""

from __future__ import annotations

import os
from typing import Any, Protocol
import warnings

import numpy as np

from audio_enhancement.errors import EnhancementError
from audio_enhancement.media.audio import AudioBuffer


class Denoiser(Protocol):
    def process(self, audio: AudioBuffer) -> AudioBuffer:
        """Return denoised audio at the same sample rate as the input."""

        ...


class DeepFilterDenoiser:
    """One reusable DeepFilterNet model for an entire batch."""

    def __init__(self, attenuation_limit_db: float | None = None) -> None:
        # None removes as much noise as the model can (the classic chain); a limit
        # caps how far any moment is lowered (the voice chain, see voice_chain.py).
        if attenuation_limit_db is not None and attenuation_limit_db <= 0:
            raise EnhancementError(
                f"Denoise attenuation limit must be positive dB, got {attenuation_limit_db}."
            )
        self._attenuation_limit_db = attenuation_limit_db
        # Model loading is deliberately lazy and isolated here. Audio-only runs
        # without --denoise must not require Torch or DeepFilterNet to import.
        os.environ["CUDA_VISIBLE_DEVICES"] = ""
        try:
            # DeepFilterNet 0.5.6 uses a deprecated path that remains available
            # in torchaudio 2.6. Suppress only its upstream migration warning.
            with warnings.catch_warnings():
                warnings.filterwarnings(
                    "ignore",
                    message=r"`torchaudio\.backend\.common\.AudioMetaData` has been moved.*",
                    category=UserWarning,
                )
                import torch
                from df.enhance import enhance, init_df
                from df.io import resample
        except ModuleNotFoundError as error:
            missing = error.name or "unknown module"
            raise EnhancementError(
                "DeepFilterNet denoising is unavailable because module "
                f"'{missing}' could not be imported. Install with "
                "`uv sync --extra denoise` in the repository root."
            ) from error

        try:
            model, state, _ = init_df(log_file=None)
        except SystemExit as error:
            raise EnhancementError(
                f"DeepFilterNet model initialization exited with status {error.code}."
            ) from error
        except (OSError, RuntimeError, ValueError) as error:
            raise EnhancementError(f"DeepFilterNet model initialization failed: {error}") from error

        self._torch: Any = torch
        self._enhance: Any = enhance
        self._resample: Any = resample
        self._model: Any = model
        self._state: Any = state

    def process(self, audio: AudioBuffer) -> AudioBuffer:
        mono = audio.to_mono()
        tensor = self._torch.from_numpy(mono.samples).unsqueeze(0)
        model_rate = int(self._state.sr())

        # DeepFilterNet requires its model rate. Resampling back afterward keeps
        # the media adapter's source/output timing contract exact.
        if mono.sample_rate != model_rate:
            tensor = self._resample(tensor, mono.sample_rate, model_rate)

        try:
            enhanced = self._enhance(
                self._model, self._state, tensor, atten_lim_db=self._attenuation_limit_db
            )
        except (RuntimeError, ValueError) as error:
            raise EnhancementError(f"DeepFilterNet enhancement failed: {error}") from error

        if mono.sample_rate != model_rate:
            enhanced = self._resample(enhanced, model_rate, mono.sample_rate)

        samples = enhanced.squeeze(0).detach().cpu().numpy().astype(np.float32)
        return AudioBuffer(np.ascontiguousarray(samples), mono.sample_rate)
