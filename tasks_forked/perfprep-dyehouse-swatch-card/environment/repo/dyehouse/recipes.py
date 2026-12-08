"""Recipes and swatches."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Recipe:
    """A named combination of dyestuffs."""

    name: str
    dyestuffs: tuple = field(default_factory=tuple)

    def __post_init__(self):
        if not self.dyestuffs:
            raise ValueError("a recipe needs at least one dyestuff")
        object.__setattr__(self, "dyestuffs", tuple(self.dyestuffs))

    @property
    def key(self):
        return "%s/%s" % (self.name, "+".join(self.dyestuffs))


@dataclass(frozen=True)
class Swatch:
    """A single piece of cloth going into a bath."""

    swatch_id: str
    recipe: Recipe
    depth: float = 1.0

    def __post_init__(self):
        if self.depth <= 0:
            raise ValueError("depth of shade must be positive")
