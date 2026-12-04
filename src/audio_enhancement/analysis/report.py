"""Measure a signal and check it against the voice-workflow goal (goal.md success criteria)."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from audio_enhancement.analysis.loudness import integrated_lufs, loudness_range_lu, true_peak_dbtp
from audio_enhancement.analysis.pauses import pause_floor_db
from audio_enhancement.analysis.source import AnalysisSignal
from audio_enhancement.analysis.spectrum import band_balance_db


# Band changes below this are measurement noise and count as unchanged (goal.md).
BAND_TOLERANCE_DB = 0.5


@dataclass(frozen=True, slots=True)
class Measurement:
    lufs: float
    true_peak_dbtp: float
    loudness_range_lu: float
    pause_floor_db: float
    # Band level relative to the 300-1200 Hz core, see spectrum.BANDS.
    bands_db: dict[str, float]


@dataclass(frozen=True, slots=True)
class Goal:
    """The delivery target and pass bars; defaults are goal.md's."""

    lufs: float = -16.0
    lufs_tolerance: float = 0.5
    ceiling_dbtp: float = -1.0
    max_loudness_range_lu: float = 8.0
    max_pause_floor_db: float = -45.0
    max_body_loss_db: float = 3.0


@dataclass(frozen=True, slots=True)
class Check:
    criterion: str
    name: str
    passed: bool
    detail: str

    def __post_init__(self) -> None:
        # Comparisons on NumPy floats yield numpy.bool_, which json cannot encode.
        object.__setattr__(self, "passed", bool(self.passed))


def measure(signal: AnalysisSignal) -> Measurement:
    samples, rate = signal.samples, signal.sample_rate
    return Measurement(
        lufs=integrated_lufs(samples, rate),
        true_peak_dbtp=true_peak_dbtp(samples),
        loudness_range_lu=loudness_range_lu(samples, rate),
        pause_floor_db=pause_floor_db(samples, rate),
        bands_db=band_balance_db(samples, rate),
    )


def band_changes_db(measurement: Measurement, reference: Measurement) -> dict[str, float]:
    return {name: value - reference.bands_db[name] for name, value in measurement.bands_db.items()}


def check_goal(measurement: Measurement, reference: Measurement | None, goal: Goal) -> list[Check]:
    """Criteria 1 to 5 of goal.md; 2, 3a and 3b need the original as reference.

    Criterion 6 (does the owner want to listen) is a listening test and never passes here.
    """

    checks = [
        Check("1", "clean pauses", measurement.pause_floor_db <= goal.max_pause_floor_db,
              f"{measurement.pause_floor_db:+.1f} dB, needs <= {goal.max_pause_floor_db:+.1f}"),
        Check("4", "even level", measurement.loudness_range_lu <= goal.max_loudness_range_lu,
              f"{measurement.loudness_range_lu:.1f} LU, needs <= {goal.max_loudness_range_lu:.1f}"),
        Check("5a", "loudness", abs(measurement.lufs - goal.lufs) <= goal.lufs_tolerance,
              f"{measurement.lufs:.1f} LUFS, needs {goal.lufs:.1f} +/- {goal.lufs_tolerance}"),
        Check("5b", "no clipping", measurement.true_peak_dbtp <= goal.ceiling_dbtp,
              f"{measurement.true_peak_dbtp:+.2f} dBTP, needs <= {goal.ceiling_dbtp:+.1f}"),
    ]
    if reference is None:
        return checks

    change = band_changes_db(measurement, reference)
    presence_boost = max(change["presence"], 0.0)
    checks[1:1] = [
        Check("2", "warmth kept", change["body"] >= -goal.max_body_loss_db,
              f"body {change['body']:+.1f} dB, needs >= {-goal.max_body_loss_db:+.1f}"),
        Check("3a", "clarity", change["presence"] > BAND_TOLERANCE_DB,
              f"presence {change['presence']:+.1f} dB, needs > {BAND_TOLERANCE_DB:+.1f}"),
        Check("3b", "no harsh sibilance", change["sibilance"] <= presence_boost + BAND_TOLERANCE_DB,
              f"sibilance {change['sibilance']:+.1f} dB, needs <= presence boost "
              f"{presence_boost:+.1f} + {BAND_TOLERANCE_DB}"),
    ]
    return checks


def as_dict(measurement: Measurement, reference: Measurement | None, goal: Goal) -> dict[str, object]:
    result: dict[str, object] = {"measurement": asdict(measurement)}
    if reference is not None:
        result["band_changes_db"] = band_changes_db(measurement, reference)
    result["checks"] = [asdict(check) for check in check_goal(measurement, reference, goal)]
    return result
