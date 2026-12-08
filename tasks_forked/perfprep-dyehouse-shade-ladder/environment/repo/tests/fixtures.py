"""Sample plant used by the tests."""

from dyehouse import Plant, Recipe, RecipeBook, Vat, VatFloor

RECIPES = (
    Recipe(
        code="NAVY-114",
        shade="deep navy",
        dyestuffs=(("reactive blue", 42.0), ("reactive black", 11.5)),
        liquor_ratio=8.0,
        fixative=2.5,
    ),
    Recipe(
        code="OLIVE-207",
        shade="olive drab",
        dyestuffs=(("reactive yellow", 18.0), ("reactive blue", 6.25), ("reactive red", 3.5)),
        liquor_ratio=6.5,
        fixative=1.75,
    ),
    Recipe(
        code="ROSE-063",
        shade="dusty rose",
        dyestuffs=(("reactive red", 9.75), ("reactive orange", 2.0)),
        liquor_ratio=10.0,
        fixative=3.25,
    ),
    Recipe(
        code="SAND-330",
        shade="pale sand",
        dyestuffs=(("reactive yellow", 4.5),),
        liquor_ratio=12.0,
        fixative=0.75,
    ),
)

VATS = (
    Vat(vat_id="JET-1", capacity_kg=220.0, hardness_ppm=95.0, ceiling_c=98.0),
    Vat(vat_id="JET-2", capacity_kg=140.0, hardness_ppm=310.0, ceiling_c=92.0),
    Vat(vat_id="WINCH-A", capacity_kg=400.0, hardness_ppm=48.0, ceiling_c=85.0),
)


def build_plant():
    book = RecipeBook(RECIPES)
    book.add_shorthand("navy", "NAVY-114")
    book.add_shorthand("olive", "OLIVE-207")
    floor = VatFloor(VATS)
    return Plant(book, floor)


def sample_sheet():
    return [
        {"lot": "L-001", "recipe": "NAVY-114", "vat": "JET-1", "goods_kg": 180.0},
        {"lot": "L-002", "recipe": "navy", "vat": "JET-1", "goods_kg": 240.0},
        {"lot": "L-003", "recipe": "OLIVE-207", "vat": "JET-2", "goods_kg": 60.0},
        {"lot": "L-004", "recipe": "ROSE-063", "vat": "WINCH-A", "goods_kg": 320.0},
        {"lot": "L-005", "recipe": "olive", "vat": "JET-2", "goods_kg": 135.0},
    ]
