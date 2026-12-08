"""A stand-in book and run, used by the tests and by the shop demo."""

from .recipes import Recipe, Lot, RecipeBook

FAMILIES = ("reactive", "vat", "acid", "disperse", "direct")


def demo_book(count=40):
    """A deterministic book of recipes."""
    recipes = []
    for i in range(count):
        channels = (
            (i * 37 % 100) / 100.0,
            (i * 61 % 100) / 100.0,
            (i * 17 % 100) / 100.0,
        )
        recipes.append(
            Recipe(
                code="R%03d" % i,
                family=FAMILIES[i % len(FAMILIES)],
                channels=channels,
                min_strength=0.15 + (i % 4) * 0.05,
                max_strength=0.80 + (i % 3) * 0.10,
            )
        )
    return RecipeBook(recipes)


def demo_lots(count=40):
    """A deterministic run of lots, including a few on unlisted cloth."""
    substrates = ("poplin", "twill", "jersey")
    lots = []
    for i in range(count):
        target = (
            (i * 23 % 90) / 100.0,
            (i * 53 % 90) / 100.0,
            (i * 11 % 90) / 100.0,
        )
        substrate = "hemp" if i % 13 == 0 else substrates[i % 3]
        lots.append(
            Lot(
                code="L%03d" % i,
                substrate=substrate,
                target=target,
                weight_kg=10.0 + i,
            )
        )
    return lots
