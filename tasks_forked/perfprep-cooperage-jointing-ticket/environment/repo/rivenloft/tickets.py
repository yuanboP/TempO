"""Shop tickets: hoop orders, heading blanks, croze checks."""

from . import rules
from .raising import raise_cask, run_of, walk_pieces, all_staves


def hoop_order(cask):
    raise_cask(cask)
    return rules.hoops_for_run(cask.run)


def heading_blank(cask):
    raise_cask(cask)
    total = 0
    for piece in walk_pieces(cask):
        if piece.kind == "heading":
            total += piece.run
    return total


def croze_check(cask, limit=None):
    if limit is None:
        limit = rules.DEFAULT_CROZE_LIMIT
    raise_cask(cask)
    for piece in walk_pieces(cask):
        if piece.kind == "cant" and piece.run > limit:
            return False
    return True


def grain_flags(cask):
    """Marks of staves whose grain sum is negative (wild stock)."""
    flagged = []
    for stave in all_staves(cask):
        if sum(stave.grain) < 0:
            flagged.append(stave.mark)
    return flagged


def loose_cluster_run(cluster):
    """Quote a cluster that has not been raised into a cask."""
    return run_of(cluster)
