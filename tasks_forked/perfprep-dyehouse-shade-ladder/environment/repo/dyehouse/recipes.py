"""Recipe book: dyestuff loadings as the colour room files them."""

from dataclasses import dataclass
from typing import Tuple

from .errors import UnknownRecipe


@dataclass(frozen=True)
class Recipe:
    """A filed dyeing recipe."""

    code: str
    shade: str
    dyestuffs: Tuple[Tuple[str, float], ...]
    liquor_ratio: float
    fixative: float

    @property
    def load(self):
        """Total dyestuff loading in grams per litre."""
        return sum(gpl for _, gpl in self.dyestuffs)

    @property
    def components(self):
        return len(self.dyestuffs)


class RecipeBook:
    """The filed recipes, plus the shorthand the floor actually types."""

    def __init__(self, recipes=()):
        self._filed = {}
        self._shorthand = {}
        for recipe in recipes:
            self.file(recipe)

    def file(self, recipe):
        self._filed[recipe.code] = recipe
        return recipe

    def add_shorthand(self, typed, code):
        self._shorthand[typed.strip().upper()] = code

    def normalise(self, code):
        """Return the Recipe the floor means when it types ``code``."""
        typed = str(code).strip().upper()
        typed = self._shorthand.get(typed, typed)
        try:
            return self._filed[typed]
        except KeyError:
            raise UnknownRecipe(code) from None

    def codes(self):
        return sorted(self._filed)

    def __len__(self):
        return len(self._filed)

    def __contains__(self, code):
        try:
            self.normalise(code)
        except UnknownRecipe:
            return False
        return True
