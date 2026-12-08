"""Rough numbers the scheduling screen puts in front of an operator."""

from .worklist import buckets


def estimated_minutes(bench, samples):
    """How long the accepted set sits on the instruments, in minutes."""
    total_ms = 0
    for sample in samples:
        profile = bench.link_for(sample.instrument).profile
        total_ms += profile.dwell_ms
    return round(total_ms / 60000.0, 4)


def reagents_needed(bench, samples):
    """Every reagent the accepted set will draw on."""
    needed = set()
    for instrument, _priority, _members in buckets(samples):
        needed.update(bench.link_for(instrument).profile.reagents)
    return sorted(needed)


def busiest_instrument(bench, samples):
    """The instrument the accepted set leans on hardest, by dwell."""
    load = {}
    for sample in samples:
        profile = bench.link_for(sample.instrument).profile
        load[sample.instrument] = load.get(sample.instrument, 0) + profile.dwell_ms
    if not load:
        return None
    return sorted(load.items(), key=lambda item: (-item[1], item[0]))[0][0]
