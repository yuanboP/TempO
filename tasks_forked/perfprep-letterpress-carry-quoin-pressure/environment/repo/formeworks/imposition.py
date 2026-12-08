"""Imposition: comparing one lockup of a chase against the next."""

from .keys import fold
from .chase import Chase


def drift(previous, revised):
    """(added, lifted) folded keys between two lockups of a chase."""
    before = previous.index()
    after = revised.index()
    added = [key for key in after if key not in before]
    lifted = [key for key in before if key not in after]
    return added, lifted


def restack(previous, revised):
    """Revised sorts with wear counts carried on from the earlier lockup."""
    standing = previous.index()
    stacked = []
    for sort in revised.sorts:
        prior = standing.get(fold(sort.key))
        if prior is None:
            stacked.append(sort.replaced(wear=0))
        else:
            stacked.append(sort.replaced(wear=prior.wear + 1))
    return stacked


def held_over(previous, roster):
    """Sorts from `previous` that a docket roster still calls for."""
    standing = previous.index()
    kept = []
    for raw in roster:
        sort = standing.get(fold(raw))
        if sort is not None:
            kept.append(sort)
    return kept


def merge(previous, revised, name=None):
    """A chase holding every sort of `revised` plus anything only `previous` had."""
    after = revised.index()
    merged = list(revised.sorts)
    for key, sort in previous.index().items():
        if key not in after:
            merged.append(sort)
    return Chase(name or revised.name, merged)
