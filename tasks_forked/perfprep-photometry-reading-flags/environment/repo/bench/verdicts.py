"""Verdicts for a single raw reading."""

from dataclasses import dataclass

from .calibration import build_curve

BAND_TAGS = {"under": "U", "over": "O", "nominal": "N"}


@dataclass(frozen=True)
class Verdict:
    raw: float
    level: float
    band: str
    drift: float
    code: str


def band_for(level, limits):
    """Place a level against a profile's limit pair."""
    low, high = limits
    if level < low:
        return "under"
    if level > high:
        return "over"
    return "nominal"


def verdict_code(band, drift):
    """Short bench code written onto the run sheet."""
    ticks = int(abs(drift) * 100)
    if ticks > 99:
        ticks = 99
    return "%s%02d" % (BAND_TAGS[band], ticks)


def assess(profile, raw):
    """Report where a raw reading sits for a profile."""
    curve = build_curve(profile)
    level = round(curve.value(raw), 4)
    band = band_for(level, profile.limits)
    drift = round(level - profile.target, 4)
    return Verdict(
        raw=raw,
        level=level,
        band=band,
        drift=drift,
        code=verdict_code(band, drift),
    )
