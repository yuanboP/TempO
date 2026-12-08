"""Reading and normalising recipes.

A recipe is written three ways around the studio: as a ``Recipe``, as a
``"shade/depth/mordant"`` slip, or as a mapping lifted straight out of the
order book.  Everything downstream works on ``Recipe``.
"""

from dataclasses import dataclass

from . import stocks
from .errors import BadRecipe, UnknownShade

DEPTHS = (1, 2, 3, 4, 5)


@dataclass(frozen=True)
class Recipe:
    shade: str
    depth: int = 3
    mordant: str = "alum"

    def slip(self):
        return "{}/{}/{}".format(self.shade, self.depth, self.mordant)


def _from_slip(text):
    parts = [p.strip() for p in text.split("/")]
    if len(parts) == 1:
        parts += ["3", "alum"]
    elif len(parts) == 2:
        parts += ["alum"]
    elif len(parts) != 3:
        raise BadRecipe(text)
    shade, depth, mordant = parts
    try:
        depth = int(depth)
    except ValueError:
        raise BadRecipe(text) from None
    return Recipe(shade.lower(), depth, mordant.lower())


def _from_mapping(data):
    try:
        shade = data["shade"]
    except KeyError:
        raise BadRecipe(repr(data)) from None
    depth = data.get("depth", 3)
    mordant = data.get("mordant", "alum")
    try:
        depth = int(depth)
    except (TypeError, ValueError):
        raise BadRecipe(repr(data)) from None
    return Recipe(str(shade).lower(), depth, str(mordant).lower())


def parse(spec):
    """Coerce whatever the studio handed us into a :class:`Recipe`."""
    if isinstance(spec, Recipe):
        return Recipe(spec.shade.lower(), int(spec.depth), spec.mordant.lower())
    if isinstance(spec, str):
        return _from_slip(spec)
    if hasattr(spec, "get") and hasattr(spec, "__getitem__"):
        return _from_mapping(spec)
    raise BadRecipe(repr(spec))


def validate(recipe):
    """Raise if the recipe cannot be made up at all."""
    if recipe.shade not in stocks.STOCK:
        raise UnknownShade(recipe.shade)
    if recipe.depth not in DEPTHS:
        raise BadRecipe("depth {!r} is off the card".format(recipe.depth))
    if recipe.mordant not in stocks.MORDANT_PULL:
        raise BadRecipe("no mordant called {!r}".format(recipe.mordant))
    return recipe


def canonical_key(spec):
    """The name the studio writes on the side of a vat."""
    recipe = validate(parse(spec))
    return recipe.slip()
