"""Order slips the clerk writes in brand legends rather than croze objects."""

from dataclasses import dataclass

from .billet import Billet


class UnknownBrand(KeyError):
    """Raised when a slip names a brand legend the loft does not house."""


@dataclass(frozen=True)
class Fill:
    """One line on a filled slip: the hanging billet and the stave count."""

    billet: Billet
    count: int


def check_count(count):
    """Accept a positive integer stave count."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer")
    return count
