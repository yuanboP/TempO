"""Recipes as they appear in the house book."""

from collections import namedtuple

_Recipe = namedtuple("Recipe", "name parts")


class Recipe(_Recipe):
    """A named shade: a name and a tuple of (pigment, grams) parts."""

    __slots__ = ()

    def __new__(cls, name, parts=()):
        return _Recipe.__new__(cls, name, tuple((p, g) for p, g in parts))

    def scaled(self, factor):
        """The same shade with every part multiplied by `factor`."""
        return Recipe(self.name, tuple((p, g * factor) for p, g in self.parts))

    def pigments(self):
        return tuple(p for p, _ in self.parts)


BOOK = (
    Recipe("harbour-blue", (("azurite", 6), ("indigo", 2))),
    Recipe("brick-red", (("madder", 9), ("ochre", 3))),
    Recipe("moss", (("weld", 8), ("indigo", 1))),
    Recipe("bruise", (("logwood", 4), ("cochineal", 5))),
    Recipe("bone", ()),
)


def by_name(name):
    for recipe in BOOK:
        if recipe.name == name:
            return recipe
    raise KeyError("no such shade: %r" % (name,))
