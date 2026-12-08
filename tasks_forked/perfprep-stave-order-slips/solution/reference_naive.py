from pathlib import Path

Path("crozeloft/slips.py").write_text(
    '''"""Order slips the clerk writes in brand legends rather than croze objects."""

from dataclasses import dataclass

from .billet import Billet
from .loft import pull_by_legend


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


def apply_order_slips(loft, slips):
    filled = []
    for slip in slips:
        row = []
        for legend, count in slip.items():
            try:
                billet = pull_by_legend(loft, legend)
            except KeyError:
                raise UnknownBrand(legend) from None
            row.append(Fill(billet, check_count(count)))
        filled.append(row)
    return filled
'''
)
