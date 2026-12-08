"""Watering programmes built from a manifold."""

from . import pressure
from . import topology


def nightly_cycle(manifold, minutes_by_zone):
    """Rows for the overnight run, one per emitter with a zone budget."""
    lookup = topology.build_lookup(manifold)
    rows = []
    for record in topology.distinct(lookup):
        minutes = minutes_by_zone.get(record.emitter.zone)
        if not minutes:
            continue
        rows.append({
            "tag": record.emitter.tag,
            "zone": record.emitter.zone,
            "minutes": minutes,
            "litres": pressure.litres(record.effective_lpm, minutes),
        })
    rows.sort(key=lambda row: (row["zone"], row["tag"]))
    return rows


def rezone_plan(manifold, moves):
    """Apply `moves` -- (tag, new zone) pairs -- and describe the result."""
    lookup = topology.build_lookup(manifold)
    applied = []
    rejected = []
    for tag, new_zone in moves:
        record = lookup.get(topology.canonical_tag(tag))
        if record is None:
            rejected.append(tag)
            continue
        applied.append({
            "tag": record.emitter.tag,
            "from": record.emitter.zone,
            "to": new_zone,
        })
    return {"applied": applied, "rejected": rejected}


def budget_for_zone(manifold, zone, minutes):
    """Total litres the named zone draws over `minutes`."""
    lookup = topology.build_lookup(manifold)
    total = 0.0
    for record in topology.distinct(lookup):
        if record.emitter.zone == zone:
            total += pressure.litres(record.effective_lpm, minutes)
    return round(total, 3)
