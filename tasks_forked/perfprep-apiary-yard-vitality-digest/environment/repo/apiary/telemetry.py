"""Small conveniences on top of a link session."""

from .link import GaugeRequest


def gauge_reading(session, hive_id):
    """Return the current gauge reading for ``hive_id``."""
    return session.submit([GaugeRequest(hive_id)])[0]


def by_hive(readings):
    """Index a list of readings by hive identifier."""
    return {r.hive_id: r for r in readings}


def brood_gap(reading, target=34.5):
    """Signed difference between a reading's brood temperature and target."""
    return round(reading.brood_temp_c - target, 3)
