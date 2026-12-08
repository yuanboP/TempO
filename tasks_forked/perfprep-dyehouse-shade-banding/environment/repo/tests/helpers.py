"""Shared fixtures for the dye house tests."""

import math

from dyehouse.lots import Lot
from dyehouse.spectra import WAVELENGTHS


def curve(seed, depth=0.25, swing=0.18):
    """Return a repeatable reflectance curve."""
    return tuple(
        depth + swing * math.sin((wl + seed * 37.0) / 41.0)
        for wl in WAVELENGTHS
    )


def lots(count, start=0):
    """Return *count* repeatable lots."""
    return [Lot("L%03d" % (start + i), curve(start + i)) for i in range(count)]
