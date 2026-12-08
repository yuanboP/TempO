
"""Which gauges cross their inundation thresholds."""

from .ordering import distinct


def inundation_flags(archive, gauge_ids, window, thresholds):
    """``gauge_id -> bool``: did the gauge reach its threshold in *window*?"""
    ordered = distinct(gauge_ids)
    fetched = archive.read_many(ordered, window)
    flags = {}
    for series in fetched:
        limit = thresholds.get(series.gauge_id)
        if limit is None:
            flags[series.gauge_id] = False
            continue
        flags[series.gauge_id] = any(value >= limit for value in series.values())
    return {gauge_id: flags[gauge_id] for gauge_id in ordered}


def flooded_gauges(flags):
    """The gauge ids whose flag is set, in table order."""
    return [gauge_id for gauge_id, flagged in flags.items() if flagged]
