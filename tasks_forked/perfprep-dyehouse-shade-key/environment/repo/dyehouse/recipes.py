"""Recipe and lot records, plus the catalog that holds them."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Step:
    """One dwell in the bath sequence."""

    minutes: int
    load: float
    temperature: int


@dataclass(frozen=True)
class Recipe:
    recipe_id: str
    code: str
    base_hue: int
    steps: tuple
    additives: tuple = ()

    @property
    def dwell(self):
        return sum(step.minutes for step in self.steps)


@dataclass(frozen=True)
class Lot:
    lot_id: str
    recipe_id: str
    metres: int
    tint_offset: int
    fabric: str


class UnknownRecipe(KeyError):
    pass


class RecipeCatalog:
    """Read-only view over the recipes a dyehouse is licensed to run."""

    def __init__(self, recipes):
        self._by_id = {}
        for recipe in recipes:
            self._by_id[recipe.recipe_id] = recipe

    def __contains__(self, recipe_id):
        return recipe_id in self._by_id

    def __len__(self):
        return len(self._by_id)

    def ids(self):
        return sorted(self._by_id)

    def recipe(self, recipe_id):
        try:
            return self._by_id[recipe_id]
        except KeyError:
            raise UnknownRecipe(recipe_id) from None

    def additives(self, lot):
        recipe = self.recipe(lot.recipe_id)
        if lot.fabric == "silk":
            return tuple(a for a in recipe.additives if a != "caustic")
        return recipe.additives


def default_catalog():
    return RecipeCatalog(
        [
            Recipe(
                "R-100",
                "AZUR",
                214,
                (Step(12, 1.4, 60), Step(20, 2.1, 72), Step(9, 0.8, 55)),
                ("levelling", "caustic"),
            ),
            Recipe(
                "R-140",
                "MADD",
                8,
                (Step(15, 1.9, 66), Step(18, 1.2, 80), Step(11, 1.7, 58), Step(6, 0.4, 44)),
                ("levelling",),
            ),
            Recipe(
                "R-205",
                "WELD",
                52,
                (Step(22, 2.4, 74), Step(13, 1.1, 63)),
                ("caustic", "softener"),
            ),
            Recipe(
                "R-260",
                "INDG",
                241,
                (Step(30, 3.1, 48), Step(14, 1.6, 52), Step(19, 2.2, 61), Step(8, 0.9, 40)),
                ("reducer", "caustic"),
            ),
            Recipe(
                "R-311",
                "OCHR",
                34,
                (Step(17, 1.3, 69), Step(21, 2.6, 77), Step(10, 1.0, 50)),
                ("softener",),
            ),
            Recipe(
                "R-380",
                "TYRN",
                307,
                (Step(26, 2.9, 71), Step(16, 1.5, 64), Step(12, 1.1, 57), Step(7, 0.6, 46)),
                ("levelling", "softener", "caustic"),
            ),
        ]
    )
