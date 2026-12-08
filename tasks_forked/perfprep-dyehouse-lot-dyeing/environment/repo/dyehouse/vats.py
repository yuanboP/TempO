"""Vats and the liquor that goes in them."""

from dataclasses import dataclass

from . import recipes, stocks
from .errors import BathRetired, FibreFault

DEFAULT_LITRES = 40.0


@dataclass(frozen=True)
class Dyed:
    skein_id: str
    shade: str
    depth: int
    uptake: float


class Vat:
    """A made-up bath sitting on the bench, keyed by its recipe slip."""

    def __init__(self, key, recipe, liquor, litres):
        self.key = key
        self.recipe = recipe
        self.liquor = liquor
        self.litres = litres
        self.immersions = 0
        self.retired = False

    def __repr__(self):
        return "<Vat {} liquor={:.4f}>".format(self.key, self.liquor)

    @property
    def shade(self):
        return self.recipe.shade

    @property
    def depth(self):
        return self.recipe.depth

    def _check(self, fibre):
        if self.retired:
            raise BathRetired(self.key)
        affinity = stocks.FIBRE_AFFINITY.get(fibre)
        if affinity is None:
            raise FibreFault("no affinity on file for {!r}".format(fibre))
        if (self.recipe.mordant, fibre) in stocks.INCOMPATIBLE:
            raise FibreFault(
                "{} will not take {} in this bath".format(fibre, self.recipe.mordant)
            )
        return affinity

    def sample(self, skein):
        """What this skein would take up, without wetting it."""
        affinity = self._check(skein.fibre)
        return round(skein.grams * affinity * self.liquor * self.recipe.depth, 4)

    def immerse(self, skein):
        """Put the skein in the bath and bring it out dyed."""
        uptake = self.sample(skein)
        self.immersions += 1
        return Dyed(skein.id, self.recipe.shade, self.recipe.depth, uptake)

    def rinse(self, dyed):
        """Wash the loose liquor back out of a dyed skein."""
        if self.retired:
            raise BathRetired(self.key)
        residue = round(dyed.uptake * (1.0 - 0.11 * self.recipe.depth / 5.0), 4)
        return Dyed(dyed.skein_id, dyed.shade, dyed.depth, residue)

    def strip(self, dyed):
        """Take a dyed skein back to bare fibre."""
        if self.retired:
            raise BathRetired(self.key)
        return Dyed(dyed.skein_id, "bare", 0, 0.0)

    def drain(self):
        self.retired = True


def charge_vat(spec, litres=DEFAULT_LITRES):
    """Make up a bath from the stock room and bring it to strength."""
    recipe = recipes.validate(recipes.parse(spec))
    key = recipe.slip()
    potency = stocks.potency(recipe.shade)
    liquor = 0.0
    for pass_no in range(1, stocks.grind_passes(recipe.shade) + 1):
        liquor += potency / (pass_no ** 1.5)
    liquor = round(liquor * stocks.MORDANT_PULL[recipe.mordant] / litres, 6)
    return Vat(key, recipe, liquor, litres)
