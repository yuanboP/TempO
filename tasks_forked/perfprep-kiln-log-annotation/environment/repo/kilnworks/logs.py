"""Thermocouple logs pulled off a controller."""

from typing import NamedTuple


class LogEntry(NamedTuple):
    minute: int
    observed_c: float


class Reading(NamedTuple):
    minute: int
    observed_c: float
    target_c: float
    deviation_c: float


def parse_log(text):
    """Parse the controller dump: ``minute,observed`` per line."""
    entries = []
    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split(",")
        if len(parts) != 2:
            raise ValueError("log line %d: expected minute,observed" % lineno)
        try:
            entries.append(LogEntry(minute=int(parts[0]), observed_c=float(parts[1])))
        except ValueError:
            raise ValueError("log line %d: bad number" % lineno)
    return entries


def worst(readings):
    """The reading furthest from its target, or None for an empty log."""
    if not readings:
        return None
    return max(readings, key=lambda r: abs(r.deviation_c))
