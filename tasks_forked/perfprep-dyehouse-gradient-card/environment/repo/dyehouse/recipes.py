"""Recipes: a named set of pigment weights over the bath channels."""

from .vessels import CHANNELS

PIGMENTS = (
    "madder",
    "weld",
    "woad",
    "cochineal",
    "logwood",
    "quercitron",
)


class Recipe:
    """A shade card entry: how much of each pigment goes into the bath."""

    __slots__ = ("name", "weights")

    def __init__(self, name, weights):
        if len(weights) != CHANNELS:
            raise ValueError("a recipe needs one weight per channel")
        self.name = name
        self.weights = tuple(float(w) for w in weights)

    def tinted(self, tint):
        """Same recipe pulled toward or away from the warm channels."""
        pulled = [
            w * (1.0 + tint) if i % 2 == 0 else w * (1.0 - tint * 0.5)
            for i, w in enumerate(self.weights)
        ]
        return Recipe(self.name + "/tint", pulled)

    def strength(self):
        return round(sum(self.weights), 9)

    def __repr__(self):
        return "Recipe(%r)" % (self.name,)


SHADE_CARD = {
    "rust": Recipe("rust", (0.62, 0.11, 0.04, 0.21, 0.09, 0.13)),
    "moss": Recipe("moss", (0.08, 0.44, 0.31, 0.05, 0.12, 0.27)),
    "slate": Recipe("slate", (0.13, 0.09, 0.48, 0.07, 0.36, 0.05)),
    "plum": Recipe("plum", (0.29, 0.06, 0.22, 0.41, 0.33, 0.08)),
}


def from_card(name):
    try:
        return SHADE_CARD[name]
    except KeyError:
        raise KeyError("no such shade on the card: %r" % (name,))
