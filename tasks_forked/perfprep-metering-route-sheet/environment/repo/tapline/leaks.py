"""Continuous-flow suspicion by district."""

from . import readings, registry


def suspect_meters(link, district, margin=0.85):
    """Meters sitting close to or above their ceiling across a district."""
    live = [m for m in registry.meters_in(district) if not m.retired]
    taken = readings.snapshot(link, [m.id for m in live])

    suspects = []
    for meter in live:
        reading = taken.get(meter.id)
        if reading is None:
            continue
        if reading >= meter.ceiling * margin:
            suspects.append(meter.id)
    return suspects


def district_spread(link, district):
    live = [m.id for m in registry.meters_in(district) if not m.retired]
    return readings.spread(readings.snapshot(link, live))
