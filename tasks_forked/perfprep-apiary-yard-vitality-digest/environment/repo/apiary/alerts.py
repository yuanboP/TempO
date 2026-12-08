"""Alarm rules for hives and yards."""

from .link import GaugeRequest
from .telemetry import by_hive, gauge_reading

CHILL_LIMIT = 32.0
SWELTER_LIMIT = 37.0
DAMP_LIMIT = 78.0


def reading_flags(reading):
    """Alarm codes raised by a single reading, sorted."""
    flags = []
    if reading.brood_temp_c < CHILL_LIMIT:
        flags.append("chill")
    if reading.brood_temp_c > SWELTER_LIMIT:
        flags.append("swelter")
    if reading.hum_pct > DAMP_LIMIT:
        flags.append("damp")
    if reading.mass_kg < 6.0:
        flags.append("light")
    return sorted(flags)


def hive_alarm(session, hive):
    """Alarm codes currently raised by one hive."""
    return reading_flags(gauge_reading(session, hive.hive_id))


def yard_alarms(session, yard):
    """Alarm codes for every hive of a yard, keyed by hive identifier."""
    hives = sorted(yard.hives, key=lambda h: h.hive_id)
    readings = by_hive(session.submit([GaugeRequest(h.hive_id) for h in hives]))
    out = {}
    for hive in hives:
        out[hive.hive_id] = reading_flags(readings[hive.hive_id])
    return out


def alarming_hives(session, yard):
    """Identifiers of the yard's hives that raise at least one alarm."""
    return [k for k, v in sorted(yard_alarms(session, yard).items()) if v]
