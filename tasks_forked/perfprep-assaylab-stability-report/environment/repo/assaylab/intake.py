"""Intake desk: one specimen at a time, as it arrives at the counter."""

from . import readings


def accept(profile_name, sample, tolerance=0.05):
    """Record a single arriving specimen against the named profile."""
    value = readings.corrected_value(profile_name, sample)
    return {
        "ident": sample.ident,
        "material": sample.material,
        "value": value,
        "within": readings.deviation(sample, value) <= tolerance,
    }
