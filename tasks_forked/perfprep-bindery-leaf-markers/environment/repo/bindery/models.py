"""Physical objects a bindery moves through the shop floor."""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Leaf:
    """One printed sheet inside a gathering."""

    slug: str
    ink: bytes
    grain: str = "long"

    def weight(self) -> int:
        return len(self.ink)


@dataclass
class Gathering:
    """A folded stack of leaves, sewn as a unit."""

    gid: str
    revision: int
    leaves: List[Leaf] = field(default_factory=list)

    def add(self, leaf: Leaf) -> "Gathering":
        self.leaves.append(leaf)
        self.revision += 1
        return self

    def slugs(self) -> List[str]:
        return [leaf.slug for leaf in self.leaves]

    def bulk(self) -> int:
        return sum(leaf.weight() for leaf in self.leaves)


@dataclass
class Volume:
    """Several gatherings bound between one pair of boards."""

    title: str
    gatherings: List[Gathering] = field(default_factory=list)

    def leaf_count(self) -> int:
        return sum(len(g.leaves) for g in self.gatherings)
