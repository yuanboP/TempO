"""Frame pressure and super-adding decisions across a yard."""

from .link import GaugeRequest
from .telemetry import by_hive

FRAME_CAPACITY_KG = 2.2


def frame_load(reading, hive):
    """Stored mass per drawn frame, in kilograms."""
    return round(reading.mass_kg / max(hive.frames, 1), 3)


def frame_pressure(session, yard):
    """Frame load for every hive of a yard, keyed by hive identifier."""
    hives = sorted(yard.hives, key=lambda h: h.hive_id)
    readings = by_hive(session.submit([GaugeRequest(h.hive_id) for h in hives]))
    return {h.hive_id: frame_load(readings[h.hive_id], h) for h in hives}


def needs_super(session, yard, ratio=0.85):
    """Hives whose frame load sits above ``ratio`` of frame capacity."""
    limit = ratio * FRAME_CAPACITY_KG
    return [k for k, v in sorted(frame_pressure(session, yard).items()) if v >= limit]
