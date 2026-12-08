
"""Capacity reporting."""


def total_level(silo):
    """How much grain the silo holds, from the admitted readings."""
    return sum(silo.admitted_reading(b).level for b in silo.bins())


def wettest(silo):
    """The bin with the highest moisture, from the admitted readings."""
    bins = silo.bins()
    if not bins:
        return None
    return max(bins, key=lambda b: silo.admitted_reading(b).moisture)


def headroom(silo, ceiling):
    """How much more each bin could take."""
    return {b: max(0, ceiling - silo.admitted_reading(b).level) for b in silo.bins()}
