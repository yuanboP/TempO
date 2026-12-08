"""Floor work that already talks to the loft."""

from .croze import brand_legend
from .loft import each_housed, pull_by_legend


def raise_shell(loft, crozes):
    """Pull the billets for a known sequence of croze objects."""
    return [loft.billet_for(croze) for croze in crozes]


def truss_hoop(loft, croze, tension):
    """Seat a hoop against the billet hanging on ``croze``."""
    billet = loft.billet_for(croze)
    return (billet.pocket, tension + billet.length_in)


def cut_bung(loft, croze, diameter):
    """Bore a bung through the blank hanging on ``croze``."""
    if diameter <= 0:
        raise ValueError("diameter must be positive")
    billet = loft.billet_for(croze)
    return (billet.grade, billet.pocket, diameter)


def season_tally(loft):
    """List every hanging blank as ``(legend, grade, pocket)``."""
    rows = []
    for croze, billet in each_housed(loft):
        rows.append((brand_legend(croze), billet.grade, billet.pocket))
    return rows


def fetch_grade(loft, legend):
    """Grade of the single blank a clerk named by brand legend."""
    return pull_by_legend(loft, legend).grade
