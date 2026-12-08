"""Physical description of a bound volume."""

from dataclasses import dataclass, field


CONDITIONS = ("sound", "foxed", "torn", "wormed")


@dataclass(frozen=True)
class Leaf:
    """A single leaf (two pages) inside a gathering."""

    leaf_id: str
    condition: str = "sound"

    def __post_init__(self):
        if self.condition not in CONDITIONS:
            raise ValueError("unknown condition: %s" % self.condition)


@dataclass(frozen=True)
class Gathering:
    """A folded and sewn group of leaves, identified by its signature."""

    signature: str
    leaves: tuple = ()

    @property
    def bulk(self):
        return len(self.leaves)


@dataclass(frozen=True)
class Volume:
    """A shelfmarked volume: an ordered run of gatherings."""

    shelfmark: str
    gatherings: tuple = ()
    binding: str = "quarter calf"

    @property
    def leaf_count(self):
        return sum(g.bulk for g in self.gatherings)


def make_volume(shelfmark, gatherings, binding="quarter calf"):
    return Volume(shelfmark=shelfmark, gatherings=tuple(gatherings), binding=binding)


def make_gathering(signature, leaves):
    return Gathering(signature=signature, leaves=tuple(leaves))
