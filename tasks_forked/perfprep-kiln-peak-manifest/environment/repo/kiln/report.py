"""Human-readable write-ups for a single profile."""

from .library import curve_for


def profile_summary(name):
    curve = curve_for(name)
    return "{0}: peak {1}C over {2} min".format(
        curve.name, curve.peak_c, curve.total_minutes
    )


def hold_table(name):
    """Minutes the curve spends within 5C of its peak, as (minute, target) rows."""
    curve = curve_for(name)
    edge = curve.peak_c - 5
    return [(step.minute, step.target_c) for step in curve.steps if step.target_c >= edge]


def cooling_note(name):
    curve = curve_for(name)
    return "{0} cools for {1} min".format(curve.name, curve.cooling_minutes)
