"""Single-answer queries used by the shelf terminal."""

from . import collation


def position_of(volume, leaf_id):
    """Folio number a named leaf sits on, or None if it is not in the volume."""
    return collation.fold_folios(volume).get(leaf_id)


def leaf_in_volume(volume, leaf_id):
    """True when a named leaf is sewn into the volume."""
    return position_of(volume, leaf_id) is not None


def leaf_by_id(volume, leaf_id):
    """The Leaf object with a given id, or None."""
    for gathering in volume.gatherings:
        for leaf in gathering.leaves:
            if leaf.leaf_id == leaf_id:
                return leaf
    return None
