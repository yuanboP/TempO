
"""The shipping manifest."""

from .sensing import take_reading


def probe(silo, bin_id):
    """A fresh reading for one bin."""
    return take_reading(bin_id, silo.contents(bin_id))


def entry(silo, bin_id):
    """One manifest line for a bin."""
    reading = probe(silo, bin_id)
    return (bin_id, reading.level, reading.moisture)


def dry_enough(silo, bin_id, limit):
    """Whether a bin is dry enough to ship."""
    return probe(silo, bin_id).moisture <= limit
