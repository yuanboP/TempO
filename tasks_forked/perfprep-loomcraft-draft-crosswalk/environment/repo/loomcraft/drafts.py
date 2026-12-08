"""The draft record itself."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Draft:
    """A weaving draft: which shaft each warp end is threaded on."""

    name: str
    shafts: int
    threading: tuple
    treadling: tuple = ()

    def __post_init__(self):
        if self.shafts < 1:
            raise ValueError("a draft needs at least one shaft")
        for end in self.threading:
            if not 0 <= end < self.shafts:
                raise ValueError("threading refers to a shaft the loom lacks")

    def relabelled(self, shift):
        """The same cloth with every shaft number moved along by ``shift``."""
        moved = tuple((end + shift) % self.shafts for end in self.threading)
        return Draft(self.name + "'", self.shafts, moved, self.treadling)

    def ends(self):
        return len(self.threading)
