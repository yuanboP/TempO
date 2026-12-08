"""Record types the controller hands back."""

from collections import namedtuple

ZoneSample = namedtuple("ZoneSample", "zone_id moisture")

ZoneReading = namedtuple("ZoneReading", "zone_id tap moisture position")


def dampest(readings):
    """The wettest reading in *readings*, or None."""
    if not readings:
        return None
    return max(readings, key=lambda r: r.moisture)


def summarise(readings):
    """A one line summary of a run of readings."""
    if not readings:
        return "no zones"
    total = sum(r.moisture for r in readings)
    return "%d zones, mean moisture %d" % (len(readings), total // len(readings))
