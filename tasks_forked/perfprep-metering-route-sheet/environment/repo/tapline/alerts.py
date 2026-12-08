"""Ceiling watch."""

from . import readings, registry


def over_ceiling(meter, reading):
    return reading > meter.ceiling


def ceiling_breaches(link, meter_ids):
    """Meters whose current index sits above their ceiling."""
    taken = readings.snapshot(link, meter_ids)
    flagged = []
    for mid in meter_ids:
        if mid in taken and over_ceiling(registry.meter(mid), taken[mid]):
            flagged.append(mid)
    return flagged


def district_breaches(link, district):
    live = [m.id for m in registry.meters_in(district) if not m.retired]
    return ceiling_breaches(link, live)
