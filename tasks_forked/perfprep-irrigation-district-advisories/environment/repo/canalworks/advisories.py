"""Gate advisories."""

from . import readings

BAND = 0.05


def advisory_for(level, target):
    """Advisory verdict for a *level* measured against *target*."""
    delta = round(level - target, 3)
    if delta > BAND:
        return "lower"
    if delta < -BAND:
        return "raise"
    return "hold"


def gauge_advisory(tag, target):
    """Advisory for one gauge, looked up by tag."""
    return advisory_for(readings.level_at(tag), target)


def advisory_note(gate_name, verdict, delta):
    """One line of operator text for an advisory."""
    return "%s: %s (%+.3f)" % (gate_name, verdict, delta)
