"""Turning a profile into the minute-by-minute setpoint it commands."""

import math

from .profiles import AMBIENT_C


def build_ramp(profile):
    """Expand a profile into a tuple of setpoints, one per elapsed minute.

    Index 0 is the ambient start; the final index is the last minute of the
    last hold.
    """
    temp = AMBIENT_C
    points = [round(temp, 4)]
    for seg in profile.segments:
        delta = seg.target_c - temp
        per_min = seg.rate_c_per_hour / 60.0
        if delta:
            span = abs(delta)
            steps = int(math.ceil(span / per_min))
            for i in range(1, steps + 1):
                frac = min(1.0, (i * per_min) / span)
                points.append(round(temp + delta * frac, 4))
        temp = seg.target_c
        points.extend([round(temp, 4)] * seg.hold_min)
    return tuple(points)


def setpoint_at(profile, minute):
    """The setpoint the profile commands at ``minute``.

    Minutes before the start read as ambient; minutes past the end of the
    schedule read as the final setpoint.
    """
    table = build_ramp(profile)
    if minute <= 0:
        return table[0]
    return table[min(minute, len(table) - 1)]


def ramp_rate_at(table, minute):
    """Degrees per minute the table is climbing at ``minute``."""
    if minute <= 0 or minute >= len(table):
        return 0.0
    return round(table[minute] - table[minute - 1], 4)
