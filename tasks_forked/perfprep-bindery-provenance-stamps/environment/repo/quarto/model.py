"""The pieces a bound volume is made of.

A volume is a sequence of gatherings.  A gathering is a folded sheet carrying a
handful of leaves, each leaf holding the impression that was pulled for it on
the press.
"""

from dataclasses import dataclass
from typing import Tuple

from .errors import UnknownGathering


@dataclass(frozen=True)
class Leaf:
    """One leaf of a gathering."""

    leaf_id: str
    gathering_id: str
    position: int
    impression: bytes

    def recto(self):
        """True when this leaf shows its right-hand face first."""
        return self.position % 2 == 0


@dataclass(frozen=True)
class Gathering:
    """A folded sheet and the leaves cut from it."""

    gathering_id: str
    leaves: Tuple[Leaf, ...]

    def in_fold_order(self):
        """The leaves of this gathering, ordered as they fall in the fold."""
        return tuple(sorted(self.leaves, key=lambda leaf: leaf.position))

    def impressions(self):
        """The impression pulled for every leaf, in fold order."""
        return [leaf.impression for leaf in self.in_fold_order()]

    def sheet_count(self):
        """How many sheets were folded to make this gathering."""
        return max(1, (len(self.leaves) + 3) // 4)


@dataclass(frozen=True)
class Volume:
    """A whole bound volume."""

    title: str
    gatherings: Tuple[Gathering, ...]

    def gathering(self, gathering_id):
        """The gathering with *gathering_id*."""
        for gathering in self.gatherings:
            if gathering.gathering_id == gathering_id:
                return gathering
        raise UnknownGathering(gathering_id)

    def leaves(self):
        """Every leaf of the volume, gathering by gathering, in fold order."""
        out = []
        for gathering in sorted(self.gatherings, key=lambda g: g.gathering_id):
            out.extend(gathering.in_fold_order())
        return out

    def leaf_count(self):
        return sum(len(gathering.leaves) for gathering in self.gatherings)
