"""Baths standing on the floor."""

from . import liquor
from .errors import BathError


class Bath:
    """A made-up bath: one recipe, one vat, one standing liquor."""

    def __init__(self, recipe, vat):
        self.recipe = recipe
        self.vat = vat
        self.standing = liquor.blend_liquor(recipe, vat)

    @property
    def key(self):
        return (self.recipe.code, self.vat.vat_id)

    def litres(self, goods_kg):
        if goods_kg <= 0:
            raise BathError("goods weight must be positive")
        return goods_kg * self.recipe.liquor_ratio

    def depth(self, goods_kg):
        """Shade depth this bath gives ``goods_kg`` of goods."""
        litres = self.litres(goods_kg)
        head = min(litres, self.vat.capacity_kg * self.recipe.liquor_ratio)
        return self.standing.strength * head / (litres + self.recipe.fixative * 10.0)

    def exhaustion(self, minutes):
        """Fraction of dyestuff taken up after ``minutes`` on the run."""
        if minutes < 0:
            raise BathError("run time must not be negative")
        rate = self.standing.salt_gpl / (self.standing.salt_gpl + 55.0)
        return 1.0 - (1.0 - rate) ** (1.0 + minutes / 30.0)

    def __repr__(self):
        return "Bath(%s, %s)" % (self.recipe.code, self.vat.vat_id)


class BathPool:
    """The baths currently standing, keyed by recipe and vat."""

    def __init__(self):
        self._standing = {}

    def acquire(self, recipe, vat):
        """Return the bath for ``recipe`` in ``vat``."""
        key = (recipe.code, vat.vat_id)
        bath = self._standing.get(key)
        if bath is None:
            bath = Bath(recipe, vat)
            self._standing[key] = bath
        return bath

    def drop(self, recipe, vat):
        self._standing.pop((recipe.code, vat.vat_id), None)

    def drain(self):
        self._standing.clear()

    def standing(self):
        return sorted(self._standing)

    def __len__(self):
        return len(self._standing)


def draw_bath(plant, code, vat_id):
    """Return a bath for ``code`` in ``vat_id``, resolved against ``plant``."""
    return Bath(plant.book.normalise(code), plant.floor.vat(vat_id))
