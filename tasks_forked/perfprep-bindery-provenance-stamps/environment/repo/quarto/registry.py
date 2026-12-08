"""Small lookups over a volume."""

from .press import Press


def gathering_ids(volume):
    """Every gathering id of *volume*, in order."""
    return sorted(gathering.gathering_id for gathering in volume.gatherings)


def leaves_of(volume, gathering_id):
    """The leaves of one gathering of *volume*, in fold order."""
    return volume.gathering(gathering_id).in_fold_order()


def seal_of(volume, gathering_id):
    """The fold seal of one gathering of *volume*."""
    return Press(volume).seal(gathering_id)
