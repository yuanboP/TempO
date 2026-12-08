"""Panels: one profile swept across a whole lot."""

from dataclasses import dataclass

from .bench import open_bench, resolve
from .profiles import band, within_band


@dataclass(frozen=True)
class PanelSummary:
    profile: str
    count: int
    mean: float
    low: float
    high: float
    band: tuple
    failures: tuple


def panel_series(lot, profile_name):
    """Every reading in the lot for one profile, in draw order."""
    resolve(profile_name)
    with open_bench(profile_name) as bench:
        return [bench.read(sample) for sample in lot.samples]


def panel_summary(lot, profile_name):
    """Aggregate one profile across the lot."""
    profile = resolve(profile_name)
    values = panel_series(lot, profile_name)
    if not values:
        return PanelSummary(profile_name, 0, 0.0, 0.0, 0.0, band(profile), ())
    failures = tuple(
        sample.sample_id
        for sample, value in zip(lot.samples, values)
        if not within_band(profile, value)
    )
    return PanelSummary(
        profile_name,
        len(values),
        round(sum(values) / len(values), 4),
        min(values),
        max(values),
        band(profile),
        failures,
    )


def panel_extremes(lot, profile_name):
    """The lowest and highest reading sample ids for one profile."""
    profile = resolve(profile_name)
    with open_bench(profile_name) as bench:
        readings = [(bench.read(sample), sample.sample_id) for sample in lot.samples]
    if not readings:
        return None
    readings.sort()
    return (readings[0][1], readings[-1][1])


def panel_drift(lot, profile_name, window=4):
    """Rolling mean of the profile's readings across the lot's draw order."""
    values = panel_series(lot, profile_name)
    drift = []
    for index in range(len(values)):
        chunk = values[max(0, index - window + 1) : index + 1]
        drift.append(round(sum(chunk) / len(chunk), 4))
    return drift
