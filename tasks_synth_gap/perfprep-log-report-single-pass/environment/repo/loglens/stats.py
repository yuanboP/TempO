"""Per-statistic queries over a single log file."""

from .parser import iter_entries


def total_entries(path):
    """Return the number of entries in the log."""
    return sum(1 for _ in iter_entries(path))


def level_count(path, level):
    """Return how many entries have the given level."""
    return sum(1 for entry in iter_entries(path) if entry.level == level)


def service_names(path):
    """Return the sorted names of every service that appears in the log."""
    return sorted({entry.service for entry in iter_entries(path)})


def entries_for_service(path, service):
    """Return how many entries the given service wrote."""
    return sum(1 for entry in iter_entries(path) if entry.service == service)


def busiest_hour(path):
    """Return the hour of day with the most entries, or None for an empty log."""
    tally = {}
    for entry in iter_entries(path):
        tally[entry.ts.hour] = tally.get(entry.ts.hour, 0) + 1
    if not tally:
        return None
    top = max(tally.values())
    return min(hour for hour, count in tally.items() if count == top)


def time_span(path):
    """Return (earliest, latest) timestamps in the log, or None for an empty log."""
    first = last = None
    for entry in iter_entries(path):
        if first is None or entry.ts < first:
            first = entry.ts
        if last is None or entry.ts > last:
            last = entry.ts
    if first is None:
        return None
    return (first, last)
