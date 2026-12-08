"""Printed cards handed to the dye floor."""

from collections import namedtuple

from . import mixing

CardEntry = namedtuple("CardEntry", "name reading")


def swatch_strip(pool, recipe, steps):
    """Readings for `recipe` at strengths 1 through `steps`."""
    if steps < 1:
        raise ValueError("a strip needs at least one step")
    strip = []
    with pool.checkout() as vessel:
        for step in range(1, steps + 1):
            vessel.reset()
            strip.append(mixing.charge_all(vessel, recipe.scaled(step)))
    return strip


def contrast_pairs(pool, recipe, others):
    """How far each recipe in `others` sits from `recipe`."""
    pairs = []
    with pool.checkout() as vessel:
        base = mixing.charge_all(vessel, recipe)
        for other in others:
            vessel.reset()
            pairs.append(CardEntry(other.name, mixing.charge_all(vessel, other) - base))
    return pairs


def label(entry):
    """The line printed under a swatch."""
    return "%-16s %05d" % (entry.name, entry.reading)
