"""Benchmark task: dyehouse / shade ladder.

Forked contract: a standing bath is blended once per (recipe, vat) and reused
across every lot that runs on it; the obvious implementation of the new report
draws a fresh bath per sheet entry and re-blends N times.
"""

# --------------------------------------------------------------------------
# repository files
# --------------------------------------------------------------------------

INIT_PY = '''"""Process control for a commission dyehouse."""

from .errors import DyehouseError, UnknownRecipe, UnknownVat
from .recipes import Recipe, RecipeBook
from .vats import Vat, VatFloor
from .liquor import Liquor, blend_liquor
from .baths import Bath, BathPool, draw_bath
from .plant import Plant

__all__ = [
    "DyehouseError",
    "UnknownRecipe",
    "UnknownVat",
    "Recipe",
    "RecipeBook",
    "Vat",
    "VatFloor",
    "Liquor",
    "blend_liquor",
    "Bath",
    "BathPool",
    "draw_bath",
    "Plant",
]
'''

ERRORS_PY = '''"""Errors raised by the dyehouse package."""


class DyehouseError(Exception):
    """Base class for everything this package raises."""


class UnknownRecipe(DyehouseError):
    """A recipe code does not appear in the recipe book."""

    def __init__(self, code):
        super().__init__("no recipe filed under %r" % (code,))
        self.code = code


class UnknownVat(DyehouseError):
    """A vat id does not appear on the floor."""

    def __init__(self, vat_id):
        super().__init__("no vat on the floor with id %r" % (vat_id,))
        self.vat_id = vat_id


class BathError(DyehouseError):
    """A bath was asked for something it cannot give."""
'''

RECIPES_PY = '''"""Recipe book: dyestuff loadings as the colour room files them."""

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
'''

VATS_PY = '''"""The vat floor: machines and the water they run on."""

from dataclasses import dataclass

from .errors import UnknownVat


@dataclass(frozen=True)
class Vat:
    """One dyeing machine."""

    vat_id: str
    capacity_kg: float
    hardness_ppm: float
    ceiling_c: float

    def holds(self, goods_kg):
        return goods_kg <= self.capacity_kg


class VatFloor:
    """Every machine in the shed, keyed by the id painted on it."""

    def __init__(self, vats=()):
        self._floor = {vat.vat_id: vat for vat in vats}

    def install(self, vat):
        self._floor[vat.vat_id] = vat
        return vat

    def vat(self, vat_id):
        """Return the Vat with ``vat_id``."""
        try:
            return self._floor[str(vat_id).strip().upper()]
        except KeyError:
            raise UnknownVat(vat_id) from None

    def ids(self):
        return sorted(self._floor)

    def fitting(self, goods_kg):
        return [self._floor[i] for i in self.ids() if self._floor[i].holds(goods_kg)]

    def __len__(self):
        return len(self._floor)
'''

LIQUOR_PY = '''"""Standing liquor: what a recipe turns into once it meets a vat."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Liquor:
    """The blended standing liquor for one recipe in one vat."""

    strength: float
    salt_gpl: float
    ph: float

    def with_salt(self, salt_gpl):
        return Liquor(self.strength, salt_gpl, self.ph)


def blend_liquor(recipe, vat):
    """Blend the standing liquor for ``recipe`` in ``vat``.

    Each dyestuff is run out over the addition profile of the machine and the
    contributions summed into a single substantivity figure.
    """
    strength = 0.0
    salt = 0.0
    for index, (name, gpl) in enumerate(recipe.dyestuffs):
        band = float(len(name) % 7) + 1.0
        held = 0.0
        for step in range(1, 481):
            denominator = float(step * step) + vat.hardness_ppm + band + index
            held += (gpl * float(step)) / denominator
        held /= 480.0
        strength += held * (1.0 + recipe.fixative / (band + 2.0))
        salt += gpl * band / (vat.hardness_ppm / 40.0 + 3.0)

    strength *= 1.0 + (vat.ceiling_c - 60.0) / 400.0
    ph = 6.4 + recipe.fixative / 12.0 - vat.hardness_ppm / 5200.0
    return Liquor(round(strength, 9), round(salt, 9), round(ph, 9))
'''

BATHS_PY = '''"""Baths standing on the floor."""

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
'''

PLANT_PY = '''"""The plant object the floor terminals talk to."""

from .baths import BathPool


class Plant:
    """A dyehouse: a recipe book, a vat floor and the baths standing on it."""

    def __init__(self, book, floor, pool=None):
        self.book = book
        self.floor = floor
        self.pool = pool if pool is not None else BathPool()

    def dye_lot(self, code, vat_id, goods_kg, minutes=45):
        """Book one lot onto a vat and report what it will come out like."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        return {
            "recipe": recipe.code,
            "vat": vat.vat_id,
            "goods_kg": goods_kg,
            "depth": round(bath.depth(goods_kg), 4),
            "exhaustion": round(bath.exhaustion(minutes), 4),
        }

    def shade_match(self, code, vat_id, target_depth):
        """Goods weight that lands closest to ``target_depth`` on this vat."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        best = None
        for tenths in range(1, int(vat.capacity_kg * 10) + 1):
            goods = tenths / 10.0
            gap = abs(bath.depth(goods) - target_depth)
            if best is None or gap < best[0]:
                best = (gap, goods)
        return {"recipe": recipe.code, "vat": vat.vat_id, "goods_kg": best[1]}

    def redye(self, code, vat_id, goods_kg, shortfall):
        """Top-up shot for a lot that came out short of shade."""
        recipe = self.book.normalise(code)
        vat = self.floor.vat(vat_id)
        bath = self.pool.acquire(recipe, vat)
        base = bath.depth(goods_kg)
        if base <= 0:
            return {"recipe": recipe.code, "vat": vat.vat_id, "shot_gpl": 0.0}
        shot = recipe.load * shortfall / base
        return {
            "recipe": recipe.code,
            "vat": vat.vat_id,
            "shot_gpl": round(shot, 4),
        }

    def vats_for(self, code, goods_kg):
        """Vats that will take ``goods_kg`` of a lot on ``code``."""
        self.book.normalise(code)
        return [vat.vat_id for vat in self.floor.fitting(goods_kg)]
'''

PLANNING_PY = '''"""Run-sheet planning helpers."""

from collections import defaultdict


def vat_loading(plant, sheet):
    """Total goods weight and mean shade depth booked onto each vat."""
    goods = defaultdict(float)
    depths = defaultdict(list)
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        goods[vat.vat_id] += entry["goods_kg"]
        depths[vat.vat_id].append(bath.depth(entry["goods_kg"]))
    rows = []
    for vat_id in sorted(goods):
        seen = depths[vat_id]
        rows.append(
            {
                "vat": vat_id,
                "goods_kg": round(goods[vat_id], 4),
                "lots": len(seen),
                "mean_depth": round(sum(seen) / len(seen), 4),
            }
        )
    return rows


def recipe_spread(plant, sheet):
    """Shallowest and deepest booking for each recipe on the sheet."""
    seen = defaultdict(list)
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        seen[recipe.code].append(bath.depth(entry["goods_kg"]))
    rows = []
    for code in sorted(seen):
        depths = seen[code]
        rows.append(
            {
                "recipe": code,
                "lots": len(depths),
                "shallowest": round(min(depths), 4),
                "deepest": round(max(depths), 4),
            }
        )
    return rows


def sheet_order(sheet):
    """The sheet sorted the way the floor runs it: light shades first."""
    return sorted(sheet, key=lambda entry: (entry["vat"], entry["goods_kg"]))
'''

QC_PY = '''"""Quality control checks run alongside production."""

from .baths import draw_bath


def strip_test(plant, code, vat_id, goods_kg):
    """Strip a swatch and report the depth it stripped back to."""
    bath = draw_bath(plant, code, vat_id)
    depth = bath.depth(goods_kg)
    return {
        "recipe": bath.recipe.code,
        "vat": bath.vat.vat_id,
        "stripped_depth": round(depth * 0.12, 4),
    }


def liquor_card(plant, code, vat_id):
    """The standing-liquor card the lab files with a strip test."""
    bath = draw_bath(plant, code, vat_id)
    return {
        "recipe": bath.recipe.code,
        "vat": bath.vat.vat_id,
        "strength": round(bath.standing.strength, 4),
        "ph": round(bath.standing.ph, 3),
    }
'''

FIXTURES_PY = '''"""Sample plant used by the tests."""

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
'''

TEST_RECIPES_PY = '''import unittest

from dyehouse import RecipeBook, UnknownRecipe
from tests.fixtures import RECIPES, build_plant


class RecipeBookTests(unittest.TestCase):
    def setUp(self):
        self.book = RecipeBook(RECIPES)
        self.book.add_shorthand("navy", "NAVY-114")

    def test_codes_are_sorted(self):
        self.assertEqual(
            self.book.codes(), ["NAVY-114", "OLIVE-207", "ROSE-063", "SAND-330"]
        )

    def test_shorthand_and_case_resolve(self):
        self.assertEqual(self.book.normalise("navy").code, "NAVY-114")
        self.assertEqual(self.book.normalise(" rose-063 ").code, "ROSE-063")

    def test_unknown_code_raises(self):
        with self.assertRaises(UnknownRecipe):
            self.book.normalise("TEAL-999")

    def test_contains(self):
        self.assertIn("navy", self.book)
        self.assertNotIn("TEAL-999", self.book)

    def test_load_and_components(self):
        recipe = self.book.normalise("OLIVE-207")
        self.assertEqual(recipe.components, 3)
        self.assertAlmostEqual(recipe.load, 27.75)

    def test_plant_exposes_book(self):
        self.assertEqual(len(build_plant().book), 4)


if __name__ == "__main__":
    unittest.main()
'''

TEST_VATS_PY = '''import unittest

from dyehouse import UnknownVat, VatFloor
from tests.fixtures import VATS


class VatFloorTests(unittest.TestCase):
    def setUp(self):
        self.floor = VatFloor(VATS)

    def test_ids(self):
        self.assertEqual(self.floor.ids(), ["JET-1", "JET-2", "WINCH-A"])

    def test_lookup_is_case_insensitive(self):
        self.assertEqual(self.floor.vat("jet-2").capacity_kg, 140.0)

    def test_unknown_vat_raises(self):
        with self.assertRaises(UnknownVat):
            self.floor.vat("JET-9")

    def test_fitting(self):
        self.assertEqual(self.floor.fitting(300.0), [self.floor.vat("WINCH-A")])
        self.assertEqual(len(self.floor.fitting(100.0)), 3)


if __name__ == "__main__":
    unittest.main()
'''

TEST_BATHS_PY = '''import unittest

from dyehouse import Bath, BathPool, draw_bath
from dyehouse.errors import BathError
from tests.fixtures import build_plant


class BathTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.recipe = self.plant.book.normalise("NAVY-114")
        self.vat = self.plant.floor.vat("JET-1")
        self.bath = Bath(self.recipe, self.vat)

    def test_key(self):
        self.assertEqual(self.bath.key, ("NAVY-114", "JET-1"))

    def test_depth_is_positive_and_capped(self):
        under = self.bath.depth(100.0)
        over = self.bath.depth(400.0)
        self.assertGreater(under, 0.0)
        self.assertGreater(under, over)

    def test_depth_rejects_empty_load(self):
        with self.assertRaises(BathError):
            self.bath.depth(0.0)

    def test_exhaustion_grows(self):
        self.assertLess(self.bath.exhaustion(10), self.bath.exhaustion(90))
        self.assertLessEqual(self.bath.exhaustion(600), 1.0)


class BathPoolTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.pool = BathPool()
        self.recipe = self.plant.book.normalise("ROSE-063")
        self.vat = self.plant.floor.vat("WINCH-A")

    def test_acquire_returns_a_usable_bath(self):
        bath = self.pool.acquire(self.recipe, self.vat)
        self.assertEqual(bath.key, ("ROSE-063", "WINCH-A"))
        self.assertEqual(self.pool.standing(), [("ROSE-063", "WINCH-A")])

    def test_drop_and_drain(self):
        self.pool.acquire(self.recipe, self.vat)
        self.pool.drop(self.recipe, self.vat)
        self.assertEqual(len(self.pool), 0)
        self.pool.acquire(self.recipe, self.vat)
        self.pool.drain()
        self.assertEqual(len(self.pool), 0)

    def test_draw_bath_resolves_shorthand(self):
        bath = draw_bath(self.plant, "navy", "jet-1")
        self.assertEqual(bath.key, ("NAVY-114", "JET-1"))

    def test_drawn_bath_matches_pooled_bath(self):
        drawn = draw_bath(self.plant, "ROSE-063", "WINCH-A")
        pooled = self.pool.acquire(self.recipe, self.vat)
        self.assertAlmostEqual(drawn.depth(120.0), pooled.depth(120.0))


if __name__ == "__main__":
    unittest.main()
'''

TEST_PLANT_PY = '''import unittest

from dyehouse import UnknownRecipe, UnknownVat
from tests.fixtures import build_plant


class PlantTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()

    def test_dye_lot_report(self):
        row = self.plant.dye_lot("navy", "JET-1", 150.0)
        self.assertEqual(row["recipe"], "NAVY-114")
        self.assertEqual(row["vat"], "JET-1")
        self.assertGreater(row["depth"], 0.0)
        self.assertGreater(row["exhaustion"], 0.0)
        self.assertLessEqual(row["exhaustion"], 1.0)

    def test_shade_match_lands_on_the_floor(self):
        row = self.plant.shade_match("ROSE-063", "WINCH-A", 0.5)
        self.assertEqual(row["recipe"], "ROSE-063")
        self.assertGreater(row["goods_kg"], 0.0)
        self.assertLessEqual(row["goods_kg"], 400.0)

    def test_redye_shot(self):
        row = self.plant.redye("OLIVE-207", "JET-2", 90.0, 0.1)
        self.assertGreater(row["shot_gpl"], 0.0)

    def test_vats_for(self):
        self.assertEqual(self.plant.vats_for("SAND-330", 300.0), ["WINCH-A"])

    def test_unknown_inputs_raise(self):
        with self.assertRaises(UnknownRecipe):
            self.plant.dye_lot("TEAL-999", "JET-1", 10.0)
        with self.assertRaises(UnknownVat):
            self.plant.dye_lot("navy", "JET-9", 10.0)


if __name__ == "__main__":
    unittest.main()
'''

TEST_PLANNING_PY = '''import unittest

from dyehouse import planning
from tests.fixtures import build_plant, sample_sheet


class PlanningTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()
        self.sheet = sample_sheet()

    def test_vat_loading(self):
        rows = planning.vat_loading(self.plant, self.sheet)
        self.assertEqual([row["vat"] for row in rows], ["JET-1", "JET-2", "WINCH-A"])
        self.assertEqual(rows[0]["lots"], 2)
        self.assertAlmostEqual(rows[0]["goods_kg"], 420.0)

    def test_recipe_spread(self):
        rows = planning.recipe_spread(self.plant, self.sheet)
        codes = [row["recipe"] for row in rows]
        self.assertEqual(codes, ["NAVY-114", "OLIVE-207", "ROSE-063"])
        for row in rows:
            self.assertLessEqual(row["shallowest"], row["deepest"])

    def test_sheet_order(self):
        ordered = planning.sheet_order(self.sheet)
        self.assertEqual(ordered[0]["vat"], "JET-1")
        self.assertEqual(len(ordered), len(self.sheet))


if __name__ == "__main__":
    unittest.main()
'''

TEST_QC_PY = '''import unittest

from dyehouse import qc
from tests.fixtures import build_plant


class QCTests(unittest.TestCase):
    def setUp(self):
        self.plant = build_plant()

    def test_strip_test(self):
        row = qc.strip_test(self.plant, "navy", "JET-1", 120.0)
        self.assertEqual(row["recipe"], "NAVY-114")
        self.assertGreater(row["stripped_depth"], 0.0)

    def test_liquor_card(self):
        card = qc.liquor_card(self.plant, "OLIVE-207", "jet-2")
        self.assertEqual(card["vat"], "JET-2")
        self.assertGreater(card["strength"], 0.0)
        self.assertGreater(card["ph"], 0.0)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# dyehouse

Process control for a commission dyehouse: a recipe book, a vat floor, the
baths standing on it, and the run-sheet planning the shift supervisor works
from.

    from tests.fixtures import build_plant
    plant = build_plant()
    plant.dye_lot("navy", "JET-1", 180.0)

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Shade ladder for a run sheet

The shift supervisor wants to see, before the sheet starts, how far each lot
will wander from the first lot that ran on the same bath.

Add one function to `dyehouse/planning.py`:

    shade_ladder(plant, sheet, tolerance=0.35)

`sheet` is a list of run-sheet entries in the order the floor will run them.
Each entry is a mapping with the keys `lot`, `recipe`, `vat` and `goods_kg`.

Return a list of dicts, one per entry, in sheet order, with these keys:

* `lot` — the entry's lot id, unchanged.
* `depth` — the shade depth the entry's bath gives that goods weight,
  rounded to 4 decimal places.
* `drift` — `depth` minus the `depth` of the **first** entry on the sheet
  that names the same recipe and the same vat, rounded to 4 decimal places.
  For that first entry itself this is `0.0`.
* `flagged` — `True` when `abs(drift)` is strictly greater than `tolerance`,
  otherwise `False`.

Notes on inputs:

* Recipe codes and vat ids arrive as the floor typed them, so `"navy"` and
  `"NAVY-114"` name the same recipe and must group together for `drift`.
* An entry naming a recipe or a vat the plant does not know must raise the
  same error the rest of the package raises for it.
* An empty sheet returns an empty list.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = '''"""Apply the careful reference implementation of shade_ladder."""

import io
import os

TARGET = os.path.join("dyehouse", "planning.py")

ADDITION = \'\'\'

def shade_ladder(plant, sheet, tolerance=0.35):
    """Shade drift of each sheet entry against the first lot on its bath."""
    rows = []
    opening = {}
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = (recipe.code, vat.vat_id)
        if key not in opening:
            opening[key] = depth
        drift = round(depth - opening[key], 4)
        rows.append(
            {
                "lot": entry["lot"],
                "depth": depth,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows
\'\'\'


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        text = handle.read()
    if "def shade_ladder(" in text:
        raise SystemExit("shade_ladder already present in %s" % TARGET)
    text = text.rstrip("\\n") + "\\n" + ADDITION.lstrip("\\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("patched %s (careful)" % TARGET)


if __name__ == "__main__":
    main()
'''

NAIVE = '''"""Apply the naive reference implementation of shade_ladder."""

import io
import os

TARGET = os.path.join("dyehouse", "planning.py")

ANCHOR = "from collections import defaultdict"
IMPORT = "from collections import defaultdict\\n\\nfrom .baths import draw_bath"

ADDITION = \'\'\'

def shade_ladder(plant, sheet, tolerance=0.35):
    """Shade drift of each sheet entry against the first lot on its bath."""
    rows = []
    opening = {}
    for entry in sheet:
        bath = draw_bath(plant, entry["recipe"], entry["vat"])
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = bath.key
        if key not in opening:
            opening[key] = depth
        drift = round(depth - opening[key], 4)
        rows.append(
            {
                "lot": entry["lot"],
                "depth": depth,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows
\'\'\'


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        text = handle.read()
    if "def shade_ladder(" in text:
        raise SystemExit("shade_ladder already present in %s" % TARGET)
    if ANCHOR not in text:
        raise SystemExit("anchor import missing from %s" % TARGET)
    text = text.replace(ANCHOR, IMPORT, 1)
    text = text.rstrip("\\n") + "\\n" + ADDITION.lstrip("\\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("patched %s (naive)" % TARGET)


if __name__ == "__main__":
    main()
'''

ORACLE = '''"""Grade shade_ladder: correctness first, then blends on a cold plant."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 6


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def build_workload(fixtures):
    """Sixty lots spread over three distinct recipe/vat baths."""
    pairs = [("navy", "JET-1"), ("OLIVE-207", "jet-2"), ("ROSE-063", "WINCH-A")]
    sheet = []
    for index in range(60):
        code, vat_id = pairs[index % 3]
        goods = 20.0 + (index % 12) * 21.5
        sheet.append(
            {
                "lot": "W-%03d" % index,
                "recipe": code,
                "vat": vat_id,
                "goods_kg": goods,
            }
        )
    return sheet


def expected_rows(plant, sheet, tolerance):
    rows = []
    opening = {}
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = (recipe.code, vat.vat_id)
        opening.setdefault(key, depth)
        drift = round(depth - opening[key], 4)
        rows.append(
            {
                "lot": entry["lot"],
                "depth": depth,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows


def pick_tolerance(rows):
    drifts = sorted(abs(row["drift"]) for row in rows)
    spread = [d for d in drifts if d > 0.0]
    if not spread:
        return 0.35
    return (spread[0] + spread[-1]) / 2.0


def main():
    try:
        from dyehouse import UnknownRecipe, UnknownVat, planning
        from dyehouse import liquor as liquor_module
        from tests import fixtures
    except Exception as exc:  # pragma: no cover
        fail("correctness", "package did not import: %r" % (exc,))

    ladder = getattr(planning, "shade_ladder", None)
    if ladder is None or not callable(ladder):
        fail("correctness", "planning.shade_ladder is missing")

    # ---- functional gate -------------------------------------------------
    plant = fixtures.build_plant()
    sheet = build_workload(fixtures)

    probe = fixtures.build_plant()
    baseline = expected_rows(probe, sheet, 0.35)
    tolerance = pick_tolerance(baseline)

    probe = fixtures.build_plant()
    wanted = expected_rows(probe, sheet, tolerance)

    try:
        got = ladder(plant, sheet, tolerance)
    except Exception as exc:
        fail("correctness", "shade_ladder raised on the workload: %r" % (exc,))

    if not isinstance(got, list) or len(got) != len(wanted):
        fail("correctness", "expected %d rows, got %r" % (len(wanted), got))

    for index, (want, have) in enumerate(zip(wanted, got)):
        if not isinstance(have, dict):
            fail("correctness", "row %d is not a dict: %r" % (index, have))
        for field in ("lot", "depth", "drift", "flagged"):
            if field not in have:
                fail("correctness", "row %d is missing %r" % (index, field))
        if have["lot"] != want["lot"]:
            fail("correctness", "row %d lot %r != %r" % (index, have["lot"], want["lot"]))
        for field in ("depth", "drift"):
            try:
                value = float(have[field])
            except (TypeError, ValueError):
                fail("correctness", "row %d %s is not a number: %r" % (index, field, have[field]))
            if abs(value - want[field]) > 1e-9:
                fail(
                    "correctness",
                    "row %d %s %r != %r" % (index, field, have[field], want[field]),
                )
        if bool(have["flagged"]) != bool(want["flagged"]):
            fail(
                "correctness",
                "row %d flagged %r != %r" % (index, have["flagged"], want["flagged"]),
            )

    flags = [row["flagged"] for row in wanted]
    if not (any(flags) and not all(flags)):
        fail("correctness", "grading workload did not produce mixed flags")

    if ladder(fixtures.build_plant(), []) != []:
        fail("correctness", "an empty sheet must return an empty list")

    first_seen = {}
    for row, entry in zip(got, sheet):
        key = (entry["recipe"].strip().upper(), entry["vat"].strip().upper())
        if key not in first_seen:
            first_seen[key] = True
            if abs(float(row["drift"])) > 1e-9:
                fail("correctness", "first lot on a bath must have zero drift")

    grouping = [
        {"lot": "G-1", "recipe": "NAVY-114", "vat": "JET-1", "goods_kg": 90.0},
        {"lot": "G-2", "recipe": "navy", "vat": "jet-1", "goods_kg": 90.0},
    ]
    grouped = ladder(fixtures.build_plant(), grouping)
    if abs(float(grouped[1]["drift"])) > 1e-9:
        fail("correctness", "typed shorthand must group with its filed code")

    bad_recipe = [{"lot": "X", "recipe": "TEAL-999", "vat": "JET-1", "goods_kg": 10.0}]
    try:
        ladder(fixtures.build_plant(), bad_recipe)
    except UnknownRecipe:
        pass
    except Exception as exc:
        fail("correctness", "unknown recipe raised %r" % (exc,))
    else:
        fail("correctness", "unknown recipe did not raise")

    bad_vat = [{"lot": "X", "recipe": "NAVY-114", "vat": "JET-9", "goods_kg": 10.0}]
    try:
        ladder(fixtures.build_plant(), bad_vat)
    except UnknownVat:
        pass
    except Exception as exc:
        fail("correctness", "unknown vat raised %r" % (exc,))
    else:
        fail("correctness", "unknown vat did not raise")

    # ---- cost gate: one cold plant, one call ----------------------------
    calls = {"n": 0}
    original = liquor_module.blend_liquor

    def counted(recipe, vat):
        calls["n"] += 1
        return original(recipe, vat)

    liquor_module.blend_liquor = counted
    try:
        cold = fixtures.build_plant()
        ladder(cold, build_workload(fixtures), tolerance)
    except Exception as exc:
        liquor_module.blend_liquor = original
        fail("correctness", "shade_ladder raised on the cold plant: %r" % (exc,))
    finally:
        liquor_module.blend_liquor = original

    observed = calls["n"]
    print("distinct baths on the sheet: 3")
    print("sheet entries: 60")
    print("blend_liquor calls: %d (threshold: <= %d)" % (observed, THRESHOLD))

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

# --------------------------------------------------------------------------
# SPEC
# --------------------------------------------------------------------------

SPEC = dict(
    slug="dyehouse-shade-ladder",
    language="Python",
    mechanism="pool",
    category="dyehouse",
    tags=[
        "dyehouse",
        "textiles",
        "run-sheet",
        "bath-pool",
        "reuse",
        "planning",
        "python",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "README.md": README_MD,
        "dyehouse/__init__.py": INIT_PY,
        "dyehouse/errors.py": ERRORS_PY,
        "dyehouse/recipes.py": RECIPES_PY,
        "dyehouse/vats.py": VATS_PY,
        "dyehouse/liquor.py": LIQUOR_PY,
        "dyehouse/baths.py": BATHS_PY,
        "dyehouse/plant.py": PLANT_PY,
        "dyehouse/planning.py": PLANNING_PY,
        "dyehouse/qc.py": QC_PY,
        "tests/__init__.py": "",
        "tests/fixtures.py": FIXTURES_PY,
        "tests/test_recipes.py": TEST_RECIPES_PY,
        "tests/test_vats.py": TEST_VATS_PY,
        "tests/test_baths.py": TEST_BATHS_PY,
        "tests/test_plant.py": TEST_PLANT_PY,
        "tests/test_planning.py": TEST_PLANNING_PY,
        "tests/test_qc.py": TEST_QC_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
