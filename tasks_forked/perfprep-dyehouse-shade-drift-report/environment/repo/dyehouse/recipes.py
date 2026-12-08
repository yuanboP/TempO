"""Dye recipe cards."""

CHANNELS = (
    "indigo",
    "madder",
    "weld",
    "cochineal",
    "logwood",
    "fustic",
    "woad",
    "gall",
    "quercitron",
    "safflower",
    "annatto",
    "orchil",
)


class Recipe(object):
    """A card of dye weights, one weight per channel."""

    __slots__ = ("code", "grams")

    def __init__(self, code, grams):
        grams = tuple(float(g) for g in grams)
        if len(grams) != len(CHANNELS):
            raise ValueError("expected %d channel weights" % len(CHANNELS))
        self.code = code
        self.grams = grams

    def total_grams(self):
        return sum(self.grams)

    def dominant(self):
        best = 0
        for i, g in enumerate(self.grams):
            if g > self.grams[best]:
                best = i
        return CHANNELS[best]

    def __eq__(self, other):
        if not isinstance(other, Recipe):
            return NotImplemented
        return self.code == other.code and self.grams == other.grams

    def __hash__(self):
        return hash((self.code, self.grams))

    def __repr__(self):
        return "Recipe(%r, %r)" % (self.code, self.grams)


def from_card(line):
    """Parse a card line of the form ``CODE: g1,g2,...``."""
    code, _, rest = line.partition(":")
    code = code.strip()
    if not code:
        raise ValueError("card has no code")
    grams = [part.strip() for part in rest.split(",")]
    return Recipe(code, grams)


def to_card(recipe):
    return "%s: %s" % (
        recipe.code,
        ",".join("%g" % g for g in recipe.grams),
    )
