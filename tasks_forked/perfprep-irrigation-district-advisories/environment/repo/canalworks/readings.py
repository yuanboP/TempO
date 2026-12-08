"""Level readings for canal gates."""

from . import telemetry


def readings_for(tags):
    """Reported level for every tag in *tags*, keyed by tag."""
    ordered = []
    seen = set()
    for tag in tags:
        if tag not in seen:
            seen.add(tag)
            ordered.append(tag)
    if not ordered:
        return {}
    return telemetry.exchange(ordered)


def level_at(tag):
    """Reported level for a single tag."""
    return readings_for([tag])[tag]


def freeboard(level, crest):
    """Distance from *level* up to the *crest* of the structure."""
    return round(crest - level, 3)
