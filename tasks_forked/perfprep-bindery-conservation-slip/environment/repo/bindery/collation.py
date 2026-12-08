"""Folio arithmetic.

Placing a leaf on a folio is not a property of the leaf: it depends on every
gathering sewn in front of it, so the whole volume is walked in sewing order.
"""

from .model import Volume


def fold_folios(volume):
    """Walk a volume in sewing order and place every leaf on a folio.

    Returns a mapping of leaf id -> folio number, numbered from 1 across the
    whole volume. Cancels (leaves recorded as torn out) still occupy a folio,
    which is why the walk cannot be short-circuited per gathering.
    """
    if not isinstance(volume, Volume):
        raise TypeError("fold_folios expects a Volume")
    folios = {}
    folio = 0
    for gathering in volume.gatherings:
        for leaf in gathering.leaves:
            folio += 1
            if leaf.leaf_id in folios:
                raise ValueError("leaf %s sewn twice" % leaf.leaf_id)
            folios[leaf.leaf_id] = folio
    return folios


def gathering_span(folios, gathering):
    """First and last folio occupied by a gathering, or None if it is empty."""
    numbers = [folios[leaf.leaf_id] for leaf in gathering.leaves if leaf.leaf_id in folios]
    if not numbers:
        return None
    return (min(numbers), max(numbers))


def signature_at(volume, folio_number):
    """Signature of the gathering holding a given folio number."""
    seen = 0
    for gathering in volume.gatherings:
        seen += gathering.bulk
        if folio_number <= seen:
            return gathering.signature
    return None
