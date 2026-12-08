
"""Crest heights across a set of gauges."""

from .ordering import distinct
from .rating import stage_to_discharge


def crest_table(archive, gauge_ids, window):
    """Peak stage and matching discharge for each distinct gauge id."""
    ordered = distinct(gauge_ids)
    fetched = archive.read_many(ordered, window)
    table = {}
    for series in fetched:
        peak = series.peak()
        table[series.gauge_id] = {
            "peak_stage": peak,
            "peak_discharge": None if peak is None else stage_to_discharge(peak),
        }
    return {gauge_id: table[gauge_id] for gauge_id in ordered}


def highest_gauge(table):
    """The gauge id with the tallest crest, or ``None`` if nothing crested."""
    crested = [(entry["peak_stage"], gauge_id) for gauge_id, entry in table.items()
               if entry["peak_stage"] is not None]
    if not crested:
        return None
    return max(crested)[1]
