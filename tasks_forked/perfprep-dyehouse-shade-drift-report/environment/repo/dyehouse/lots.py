"""Dye lots: a batch of recipes fired against one target shade."""

from . import blending, vats


class Lot(object):
    """A production lot."""

    __slots__ = ("ref", "capacity", "target", "recipes")

    def __init__(self, ref, capacity, target, recipes):
        self.ref = ref
        self.capacity = capacity
        self.target = float(target)
        self.recipes = tuple(recipes)

    def __len__(self):
        return len(self.recipes)

    def __repr__(self):
        return "Lot(%r, %d recipes)" % (self.ref, len(self.recipes))


def build_lot(ref, recipes, target=0.0, capacity=vats.DEFAULT_CAPACITY):
    return Lot(ref, capacity, target, recipes)


def run_lot(lot):
    """Blend every recipe in the lot and return code -> shade."""
    out = {}
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            out[recipe.code] = round(vat.reading(), 6)
    return out


def lot_span(lot):
    """Return (lowest shade, highest shade) across the lot."""
    low = None
    high = None
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            shade = vat.reading()
            if low is None or shade < low:
                low = shade
            if high is None or shade > high:
                high = shade
    if low is None:
        return (0.0, 0.0)
    return (round(low, 6), round(high, 6))
