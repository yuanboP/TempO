"""Deterministic bench runs used by the tests and the demo book."""

from .model import Swatch
from .spectra import PIGMENTS

NAMES = tuple(sorted(PIGMENTS))


def sample_run(count, seed=7):
    """A reproducible run of ``count`` mixed swatches."""
    swatches = []
    state = seed
    for i in range(count):
        state = (state * 1103515245 + 12345) % 2147483648
        first = NAMES[state % len(NAMES)]
        second = NAMES[(state // 17) % len(NAMES)]
        parts_a = 1 + (state // 3) % 9
        parts_b = 1 + (state // 29) % 9
        if first == second:
            pigments = ((first, parts_a),)
        else:
            pigments = ((first, parts_a), (second, parts_b))
        swatches.append(Swatch("S%04d" % i, pigments))
    return swatches
