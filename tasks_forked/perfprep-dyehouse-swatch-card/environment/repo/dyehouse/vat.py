"""The vat: a working stand that holds prepared baths."""

from .bath import DEFAULT_LIQUOR_RATIO, prepare_bath
from .report import Dyed


class Vat:
    """A stand of baths, keyed by recipe.

    A vat is drained by :meth:`drain`, or by leaving its ``with`` block.
    """

    def __init__(self, liquor_ratio=DEFAULT_LIQUOR_RATIO, label="vat"):
        self.liquor_ratio = float(liquor_ratio)
        self.label = label
        self._baths = {}

    def bath_for(self, recipe):
        """The bath this vat uses for ``recipe``."""
        key = (recipe.key, self.liquor_ratio)
        bath = self._baths.get(key)
        if bath is None:
            bath = prepare_bath(recipe, self.liquor_ratio)
            self._baths[key] = bath
        return bath

    def dye(self, swatch):
        """Dip one swatch and record the result."""
        bath = self.bath_for(swatch.recipe)
        strength, shade = bath.strike(swatch.depth)
        return Dyed(
            swatch_id=swatch.swatch_id,
            recipe_name=swatch.recipe.name,
            shade=shade,
            strength=strength,
            liquor_ratio=self.liquor_ratio,
        )

    def standing(self):
        """Recipe keys currently standing in this vat."""
        return sorted(key for key, _ratio in self._baths)

    def drain(self):
        self._baths.clear()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        self.drain()
        return False

    def __repr__(self):
        return "<Vat %s ratio=%g standing=%d>" % (
            self.label,
            self.liquor_ratio,
            len(self._baths),
        )
