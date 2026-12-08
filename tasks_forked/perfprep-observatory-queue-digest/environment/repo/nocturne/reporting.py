"""Summaries the duty astronomer reads before the dome opens."""

from .registry import ProfileRegistry


def band_coverage(queue):
    """Instrument -> the bands this queue actually asks that instrument for."""
    registry = ProfileRegistry()
    coverage = {}
    for obs in queue:
        bands = registry.bands(obs.instrument)
        seen = coverage.setdefault(obs.instrument, set())
        if obs.band in bands:
            seen.add(obs.band)
    return {key: sorted(value) for key, value in coverage.items()}


def settle_budget(queue):
    """Seconds the queue spends waiting for instruments to settle."""
    registry = ProfileRegistry()
    total = 0
    for obs in queue:
        total += registry.profile(obs.instrument)["settle"]
    return total


def throughput_table(queue):
    """(ident, throughput) for every observation, None when the band is absent."""
    registry = ProfileRegistry()
    rows = []
    for obs in queue:
        band = registry.bands(obs.instrument).get(obs.band)
        rows.append((obs.ident, band["throughput"] if band else None))
    return rows


def instruments_used(queue):
    """The instruments a queue names, in the order they first appear."""
    order = []
    for obs in queue:
        if obs.instrument not in order:
            order.append(obs.instrument)
    return order
