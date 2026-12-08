"""One-off helpers for when there is no run in progress."""

from .bath import DEFAULT_LIQUOR_RATIO
from .vat import Vat


def dye_one(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dip a single swatch and return its :class:`Dyed` record."""
    with Vat(liquor_ratio=liquor_ratio, label="one-off") as vat:
        return vat.dye(swatch)


def shade_of(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """The shade a swatch would come out at."""
    return dye_one(swatch, liquor_ratio=liquor_ratio).shade
