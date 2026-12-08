"""Assay profiles: what the bench is trimmed for."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    """A single assay channel and the band a lot is graded against."""

    name: str
    channel: str
    target: float
    tolerance: float
    gain: float
    offset: float
    warm_cycles: int


PROFILES = {
    "moisture": Profile("moisture", "ir_940", 13.5, 4.0, 0.0125, 1.75, 900),
    "protein": Profile("protein", "nir_1680", 11.2, 3.2, 0.0090, 2.10, 1200),
    "ash": Profile("ash", "uv_310", 2.60, 0.90, 0.0021, 0.35, 750),
    "oil": Profile("oil", "nir_2100", 5.40, 1.60, 0.0044, 1.10, 1050),
}

CHANNELS = tuple(profile.channel for profile in PROFILES.values())


def within_band(profile, value):
    """True when a reading sits inside the profile's grading band."""
    return abs(value - profile.target) <= profile.tolerance + 1e-9


def band(profile):
    """The (low, high) grading band for a profile."""
    return (
        round(profile.target - profile.tolerance, 4),
        round(profile.target + profile.tolerance, 4),
    )
