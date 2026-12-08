"""Bench checks, run when a crate of new vessels arrives.

The bench sits away from the floor and has no rack of its own.
"""

from . import mixing
from .recipes import Recipe

BENCH = Recipe("bench-grey", (("ochre", 4), ("gall", 2)))
BENCH_TOLERANCE = 250


def bench_reading(capacity_ml=None):
    """The reading the bench shade gives on a vessel of `capacity_ml`."""
    if capacity_ml is None:
        return mixing.mix_sample(BENCH)
    return mixing.mix_sample(BENCH, capacity_ml)


def within_tolerance(reading, expected):
    return abs(reading - expected) <= BENCH_TOLERANCE
