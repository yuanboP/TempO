"""Floor calibration: what the bench probes before a run starts."""

from .blending import preview_reading
from .recipes import from_card

BENCH_LOAD = 1.0


def bench_probe(shade_name):
    """One bench probe, taken before the floor is warm."""
    return preview_reading(from_card(shade_name), BENCH_LOAD)


def trim_drift(shade_name):
    """How far the bench probe sits from a flat unity read."""
    probe = bench_probe(shade_name)
    flat = from_card(shade_name).weights
    return round(sum(p - f for p, f in zip(probe, flat)), 9)
