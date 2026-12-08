"""Recipes, lots and the book that holds them."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Recipe:
    """A dye recipe: three channel loadings plus a usable strength window."""

    code: str
    family: str
    channels: tuple
    min_strength: float = 0.20
    max_strength: float = 1.00

    def __post_init__(self):
        if len(self.channels) != 3:
            raise ValueError("a recipe has three channels")
        if not (0.0 < self.min_strength <= self.max_strength <= 1.5):
            raise ValueError("bad strength window for %s" % self.code)


@dataclass(frozen=True)
class Lot:
    """A length of cloth waiting for a shade."""

    code: str
    substrate: str
    target: tuple
    weight_kg: float = 25.0

    def __post_init__(self):
        if len(self.target) != 3:
            raise ValueError("a target has three channels")


class RecipeBook:
    """The recipes a dyehouse is currently willing to run."""

    def __init__(self, recipes=()):
        self._recipes = []
        self._by_code = {}
        for recipe in recipes:
            self.add(recipe)

    def add(self, recipe):
        if recipe.code in self._by_code:
            raise ValueError("duplicate recipe code: %s" % recipe.code)
        self._recipes.append(recipe)
        self._by_code[recipe.code] = recipe
        return recipe

    def get(self, code):
        return self._by_code.get(code)

    def codes(self):
        return [r.code for r in self._recipes]

    def families(self):
        seen = []
        for r in self._recipes:
            if r.family not in seen:
                seen.append(r.family)
        return seen

    def in_family(self, family):
        return [r for r in self._recipes if r.family == family]

    def __iter__(self):
        return iter(self._recipes)

    def __len__(self):
        return len(self._recipes)

    def __repr__(self):
        return "RecipeBook(%d recipes)" % len(self._recipes)


def load_book(records):
    """Build a book from plain records, as read off a worksheet."""
    book = RecipeBook()
    for record in records:
        book.add(
            Recipe(
                code=record["code"],
                family=record.get("family", "unfiled"),
                channels=tuple(float(c) for c in record["channels"]),
                min_strength=float(record.get("min_strength", 0.20)),
                max_strength=float(record.get("max_strength", 1.00)),
            )
        )
    return book
