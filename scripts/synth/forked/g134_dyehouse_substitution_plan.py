"""Benchmark task: dyehouse substitution plan.

Forked contract (from a stream that reuses one internal buffer while a
per-chunk feature allocates N times): a projection table is compiled once per
bulk operation and reused across every item; the package also ships single-item
convenience helpers that compile a fresh table each call.  The obvious
implementation of the new bulk feature drives one of those single-item helpers
in a loop.
"""

INIT_PY = r'''"""dyehouse -- match fabric lots to dye recipes."""

from .recipes import Recipe, Lot, RecipeBook, load_book
from .substrate import SUBSTRATES, absorption, bleed, known
from .gamut import Candidate, Gamut, compile_gamut, rank_shades, best_shade, project
from .tolerance import band_for, within
from .api import (
    shade_of,
    shortlist_for,
    shade_table,
    coverage_report,
    family_spread,
)
from . import samples

__all__ = [
    "Recipe",
    "Lot",
    "RecipeBook",
    "load_book",
    "SUBSTRATES",
    "absorption",
    "bleed",
    "known",
    "Candidate",
    "Gamut",
    "compile_gamut",
    "rank_shades",
    "best_shade",
    "project",
    "band_for",
    "within",
    "shade_of",
    "shortlist_for",
    "shade_table",
    "coverage_report",
    "family_spread",
    "samples",
]
'''

SUBSTRATE_PY = r'''"""Cloth constants.

A recipe is a set of dye channel loadings.  What ends up on the cloth also
depends on what the cloth does to the dye, so every projection is taken against
one of the substrates below.
"""

SUBSTRATES = ("poplin", "twill", "jersey")

_ABSORPTION = {
    "poplin": (0.94, 0.91, 0.88),
    "twill": (0.86, 0.90, 0.83),
    "jersey": (1.02, 0.97, 1.05),
}

_BLEED = {
    "poplin": 0.012,
    "twill": 0.021,
    "jersey": 0.007,
}


def known(substrate):
    """True when the substrate has published constants."""
    return substrate in _ABSORPTION


def absorption(substrate):
    """Per-channel absorption factors for a substrate."""
    try:
        return _ABSORPTION[substrate]
    except KeyError:
        raise KeyError("unknown substrate: %r" % (substrate,))


def bleed(substrate):
    """Flat channel lift contributed by the cloth itself."""
    return _BLEED.get(substrate, 0.0)
'''

RECIPES_PY = r'''"""Recipes, lots and the book that holds them."""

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
'''

GAMUT_PY = r'''"""Projection of a book onto cloth, and ranking against a target."""

from dataclasses import dataclass
from math import sqrt

from .substrate import SUBSTRATES, absorption, bleed

LADDER_STEPS = 16


@dataclass(frozen=True)
class Candidate:
    """One recipe at one strength, with its distance from a target."""

    recipe: str
    strength: float
    delta: float


class Gamut:
    """Every (recipe, strength) a book can put on each substrate."""

    __slots__ = ("by_substrate", "size")

    def __init__(self, by_substrate):
        self.by_substrate = by_substrate
        self.size = sum(len(v) for v in by_substrate.values())

    def points(self, substrate):
        return self.by_substrate.get(substrate, ())

    def __repr__(self):
        return "Gamut(%d points)" % self.size


def ladder(recipe):
    """The strengths a recipe is walked through when it is projected."""
    lo = recipe.min_strength
    hi = recipe.max_strength
    if LADDER_STEPS < 2 or hi <= lo:
        return [lo]
    step = (hi - lo) / (LADDER_STEPS - 1)
    return [lo + step * i for i in range(LADDER_STEPS)]


def project(recipe, strength, substrate):
    """Where a recipe at a strength lands on a substrate."""
    factors = absorption(substrate)
    lift = bleed(substrate)
    return tuple(
        min(1.0, recipe.channels[i] * strength * factors[i] + lift) for i in range(3)
    )


def delta(point, target):
    """Distance between a projected point and a target."""
    return sqrt(
        (point[0] - target[0]) ** 2
        + (point[1] - target[1]) ** 2
        + (point[2] - target[2]) ** 2
    )


def compile_gamut(book):
    """Project every recipe in the book onto every substrate."""
    by_substrate = {}
    for substrate in SUBSTRATES:
        by_substrate[substrate] = []
    for recipe in book:
        for strength in ladder(recipe):
            for substrate in SUBSTRATES:
                by_substrate[substrate].append(
                    (recipe.code, strength, project(recipe, strength, substrate))
                )
    for substrate in by_substrate:
        by_substrate[substrate].sort(key=lambda entry: (entry[2][0], entry[0]))
    return Gamut(by_substrate)


def rank_shades(gamut, lot):
    """Candidates for a lot, nearest first, one entry per recipe."""
    best = {}
    target = lot.target
    for code, strength, point in gamut.points(lot.substrate):
        d = delta(point, target)
        current = best.get(code)
        if current is None or d < current[1] - 1e-12:
            best[code] = (strength, d)
    ranked = [Candidate(code, s, d) for code, (s, d) in best.items()]
    ranked.sort(key=lambda c: (c.delta, c.recipe))
    return ranked


def best_shade(gamut, lot):
    """The nearest candidate for a lot, or None."""
    ranked = rank_shades(gamut, lot)
    return ranked[0] if ranked else None
'''

TOLERANCE_PY = r'''"""How far off a shade is allowed to be before a dyer will not take it."""

BANDS = {
    "poplin": 0.09,
    "twill": 0.11,
    "jersey": 0.07,
}

DEFAULT_BAND = 0.10


def band_for(substrate):
    """The tolerance band that applies on a substrate."""
    return BANDS.get(substrate, DEFAULT_BAND)


def within(candidate, substrate):
    """True when a candidate sits inside the band for a substrate."""
    return candidate is not None and candidate.delta <= band_for(substrate)
'''

API_PY = r'''"""The calls the floor actually makes."""

from .gamut import compile_gamut, rank_shades, best_shade
from .tolerance import band_for, within


def shade_of(book, lot):
    """The nearest recipe for a single lot, or None."""
    return best_shade(compile_gamut(book), lot)


def shortlist_for(book, lot, limit=4):
    """Ranked candidates for a single lot, nearest first."""
    return rank_shades(compile_gamut(book), lot)[:limit]


def shade_table(book, lots):
    """Lot code -> nearest candidate, for a run of lots."""
    gamut = compile_gamut(book)
    return {lot.code: best_shade(gamut, lot) for lot in lots}


def coverage_report(book, lots):
    """Split a run into lots the book covers and lots it does not."""
    gamut = compile_gamut(book)
    inside = []
    outside = []
    for lot in lots:
        candidate = best_shade(gamut, lot)
        if within(candidate, lot.substrate):
            inside.append(lot.code)
        else:
            outside.append(lot.code)
    return {"inside": inside, "outside": outside}


def family_spread(book, lots):
    """How often each recipe family wins across a run."""
    gamut = compile_gamut(book)
    spread = {family: 0 for family in book.families()}
    for lot in lots:
        candidate = best_shade(gamut, lot)
        if candidate is None:
            continue
        recipe = book.get(candidate.recipe)
        if recipe is not None:
            spread[recipe.family] = spread.get(recipe.family, 0) + 1
    return spread


def band_of(lot):
    """The tolerance band a lot is judged against."""
    return band_for(lot.substrate)
'''

SAMPLES_PY = r'''"""A stand-in book and run, used by the tests and by the shop demo."""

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
'''

TEST_RECIPES_PY = r'''import unittest

from dyehouse.recipes import Recipe, Lot, RecipeBook, load_book


class RecipeBookTest(unittest.TestCase):
    def test_load_book(self):
        book = load_book(
            [
                {"code": "A1", "family": "vat", "channels": [0.1, 0.2, 0.3]},
                {"code": "A2", "family": "vat", "channels": [0.4, 0.5, 0.6]},
                {"code": "B1", "family": "acid", "channels": [0.7, 0.1, 0.0]},
            ]
        )
        self.assertEqual(len(book), 3)
        self.assertEqual(book.codes(), ["A1", "A2", "B1"])
        self.assertEqual(book.families(), ["vat", "acid"])
        self.assertEqual([r.code for r in book.in_family("vat")], ["A1", "A2"])

    def test_duplicate_codes_rejected(self):
        book = RecipeBook([Recipe("A1", "vat", (0.1, 0.2, 0.3))])
        with self.assertRaises(ValueError):
            book.add(Recipe("A1", "acid", (0.4, 0.4, 0.4)))

    def test_shape_is_checked(self):
        with self.assertRaises(ValueError):
            Recipe("A1", "vat", (0.1, 0.2))
        with self.assertRaises(ValueError):
            Lot("L1", "poplin", (0.1, 0.2))

    def test_missing_recipe_is_none(self):
        book = RecipeBook([Recipe("A1", "vat", (0.1, 0.2, 0.3))])
        self.assertIsNone(book.get("ZZ"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_GAMUT_PY = r'''import unittest

from dyehouse import samples
from dyehouse.gamut import (
    LADDER_STEPS,
    compile_gamut,
    ladder,
    project,
    rank_shades,
    best_shade,
)
from dyehouse.recipes import Recipe, Lot, RecipeBook
from dyehouse.substrate import SUBSTRATES


class GamutTest(unittest.TestCase):
    def test_ladder_spans_the_window(self):
        recipe = Recipe("A1", "vat", (0.5, 0.5, 0.5), 0.20, 1.00)
        steps = ladder(recipe)
        self.assertEqual(len(steps), LADDER_STEPS)
        self.assertAlmostEqual(steps[0], 0.20)
        self.assertAlmostEqual(steps[-1], 1.00)

    def test_projection_is_clamped(self):
        recipe = Recipe("A1", "vat", (1.0, 1.0, 1.0), 0.20, 1.00)
        point = project(recipe, 1.0, "jersey")
        self.assertTrue(all(c <= 1.0 for c in point))

    def test_gamut_covers_every_substrate(self):
        book = RecipeBook(
            [
                Recipe("A1", "vat", (0.1, 0.2, 0.3)),
                Recipe("A2", "acid", (0.6, 0.5, 0.4)),
            ]
        )
        gamut = compile_gamut(book)
        for substrate in SUBSTRATES:
            self.assertEqual(len(gamut.points(substrate)), 2 * LADDER_STEPS)
        self.assertEqual(gamut.size, 3 * 2 * LADDER_STEPS)

    def test_ranking_is_one_row_per_recipe(self):
        book = samples.demo_book(12)
        gamut = compile_gamut(book)
        lot = Lot("L1", "twill", (0.3, 0.4, 0.5))
        ranked = rank_shades(gamut, lot)
        self.assertEqual(len(ranked), 12)
        self.assertEqual(len({c.recipe for c in ranked}), 12)
        deltas = [c.delta for c in ranked]
        self.assertEqual(deltas, sorted(deltas))
        self.assertEqual(best_shade(gamut, lot), ranked[0])

    def test_unlisted_substrate_has_no_candidates(self):
        gamut = compile_gamut(samples.demo_book(5))
        lot = Lot("L1", "hemp", (0.3, 0.4, 0.5))
        self.assertEqual(rank_shades(gamut, lot), [])
        self.assertIsNone(best_shade(gamut, lot))


if __name__ == "__main__":
    unittest.main()
'''

TEST_API_PY = r'''import unittest

from dyehouse import api, samples
from dyehouse.gamut import compile_gamut, rank_shades, best_shade
from dyehouse.recipes import Lot
from dyehouse.tolerance import band_for


class ApiTest(unittest.TestCase):
    def setUp(self):
        self.book = samples.demo_book(20)
        self.lots = samples.demo_lots(12)

    def test_shade_of_matches_the_ranking(self):
        gamut = compile_gamut(self.book)
        for lot in self.lots:
            self.assertEqual(api.shade_of(self.book, lot), best_shade(gamut, lot))

    def test_shortlist_is_truncated(self):
        lot = Lot("L1", "poplin", (0.2, 0.3, 0.4))
        gamut = compile_gamut(self.book)
        self.assertEqual(
            api.shortlist_for(self.book, lot, 3), rank_shades(gamut, lot)[:3]
        )
        self.assertEqual(len(api.shortlist_for(self.book, lot)), 4)

    def test_shade_table_keys_every_lot(self):
        table = api.shade_table(self.book, self.lots)
        self.assertEqual(sorted(table), sorted(lot.code for lot in self.lots))

    def test_coverage_splits_the_run(self):
        report = api.coverage_report(self.book, self.lots)
        codes = [lot.code for lot in self.lots]
        self.assertEqual(sorted(report["inside"] + report["outside"]), sorted(codes))
        self.assertIn("L000", report["outside"])

    def test_family_spread_totals_the_matched_lots(self):
        spread = api.family_spread(self.book, self.lots)
        matched = sum(
            1 for lot in self.lots if api.shade_of(self.book, lot) is not None
        )
        self.assertEqual(sum(spread.values()), matched)

    def test_band_of(self):
        self.assertEqual(api.band_of(Lot("L1", "twill", (0, 0, 0))), band_for("twill"))


if __name__ == "__main__":
    unittest.main()
'''

ORACLE = r'''import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 3


def fail(kind, detail=""):
    if detail:
        print("detail: " + detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    import dyehouse
    from dyehouse import api, samples, tolerance
    from dyehouse import gamut as gamut_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")

plan = getattr(api, "substitution_plan", None)
if not callable(plan):
    fail("correctness", "dyehouse.api.substitution_plan is missing")


def expected(book, lots, limit):
    gamut = gamut_mod.compile_gamut(book)
    entries = []
    unmatched = []
    for lot in lots:
        ranked = gamut_mod.rank_shades(gamut, lot)
        band = tolerance.band_for(lot.substrate)
        if not ranked:
            entries.append(
                {
                    "lot": lot.code,
                    "primary": None,
                    "strength": None,
                    "delta": None,
                    "alternates": [],
                }
            )
            unmatched.append(lot.code)
            continue
        head = ranked[0]
        alternates = [c.recipe for c in ranked[1:] if c.delta <= band][:limit]
        entries.append(
            {
                "lot": lot.code,
                "primary": head.recipe,
                "strength": round(head.strength, 4),
                "delta": round(head.delta, 4),
                "alternates": alternates,
            }
        )
    return {"entries": entries, "unmatched": unmatched}


# ---- functional gate -------------------------------------------------------
gate_book = samples.demo_book(24)
for limit in (1, 2, 3, 6):
    gate_lots = samples.demo_lots(14)
    try:
        got = plan(gate_book, gate_lots, limit=limit)
    except Exception:
        traceback.print_exc()
        fail("correctness", "substitution_plan raised (limit=%d)" % limit)
    if got != expected(gate_book, gate_lots, limit):
        fail("correctness", "wrong plan at limit=%d" % limit)

try:
    empty = plan(gate_book, [], limit=3)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on an empty run")
if empty != {"entries": [], "unmatched": []}:
    fail("correctness", "wrong plan for an empty run")

default_lots = samples.demo_lots(7)
try:
    defaulted = plan(gate_book, default_lots)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised without an explicit limit")
if defaulted != expected(gate_book, default_lots, 3):
    fail("correctness", "wrong plan with the default limit")

small_book = samples.demo_book(3)
small_lots = samples.demo_lots(5)
try:
    small = plan(small_book, small_lots, limit=9)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on a short book")
if small != expected(small_book, small_lots, 9):
    fail("correctness", "wrong plan on a short book")

# ---- instrumentation, from outside the package -----------------------------
original = gamut_mod.compile_gamut
counter = [0]


def counted(*args, **kwargs):
    counter[0] += 1
    return original(*args, **kwargs)


patched = 0
for name, module in list(sys.modules.items()):
    if module is None:
        continue
    if name != "dyehouse" and not name.startswith("dyehouse."):
        continue
    try:
        members = list(vars(module).items())
    except TypeError:
        continue
    for attr, value in members:
        if value is original:
            setattr(module, attr, counted)
            patched += 1
if patched == 0:
    fail("correctness", "could not instrument the projection step")

work_book = samples.demo_book(40)
work_lots = samples.demo_lots(40)
counter[0] = 0
try:
    plan(work_book, work_lots, limit=3)
except Exception:
    traceback.print_exc()
    fail("correctness", "substitution_plan raised on the measured run")
observed = counter[0]

print("lots in the measured run: %d" % len(work_lots))
print("gamut compilations observed: %d" % observed)
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

CAREFUL = r'''import os

PATH = os.path.join("dyehouse", "api.py")

BLOCK = """

def substitution_plan(book, lots, limit=3):
    "Nearest recipe plus in-band alternates for every lot in a run."
    gamut = compile_gamut(book)
    entries = []
    unmatched = []
    for lot in lots:
        ranked = rank_shades(gamut, lot)
        band = band_for(lot.substrate)
        if not ranked:
            entries.append(
                {
                    "lot": lot.code,
                    "primary": None,
                    "strength": None,
                    "delta": None,
                    "alternates": [],
                }
            )
            unmatched.append(lot.code)
            continue
        head = ranked[0]
        alternates = [c.recipe for c in ranked[1:] if c.delta <= band][:limit]
        entries.append(
            {
                "lot": lot.code,
                "primary": head.recipe,
                "strength": round(head.strength, 4),
                "delta": round(head.delta, 4),
                "alternates": alternates,
            }
        )
    return {"entries": entries, "unmatched": unmatched}
"""

with open(PATH) as handle:
    source = handle.read()
if "def substitution_plan(" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with open(PATH, "w") as handle:
    handle.write(source)
print("applied careful implementation to " + PATH)
'''

NAIVE = r'''import os

PATH = os.path.join("dyehouse", "api.py")

BLOCK = """

def substitution_plan(book, lots, limit=3):
    "Nearest recipe plus in-band alternates for every lot in a run."
    entries = []
    unmatched = []
    for lot in lots:
        ranked = shortlist_for(book, lot, limit + 1)
        band = band_for(lot.substrate)
        if not ranked:
            entries.append(
                {
                    "lot": lot.code,
                    "primary": None,
                    "strength": None,
                    "delta": None,
                    "alternates": [],
                }
            )
            unmatched.append(lot.code)
            continue
        head = ranked[0]
        alternates = [c.recipe for c in ranked[1:] if c.delta <= band][:limit]
        entries.append(
            {
                "lot": lot.code,
                "primary": head.recipe,
                "strength": round(head.strength, 4),
                "delta": round(head.delta, 4),
                "alternates": alternates,
            }
        )
    return {"entries": entries, "unmatched": unmatched}
"""

with open(PATH) as handle:
    source = handle.read()
if "def substitution_plan(" not in source:
    source = source.rstrip("\n") + "\n" + BLOCK
with open(PATH, "w") as handle:
    handle.write(source)
print("applied naive implementation to " + PATH)
'''

INSTRUCTION = r'''## Add a substitution plan

When a run comes in, a dyer has to pull a shortlist for each lot one at a time
and then copy the results onto the run sheet by hand. Give them the run sheet
directly.

Add `substitution_plan` to `dyehouse/api.py`:

```python
substitution_plan(book, lots, limit=3) -> dict
```

`book` is a `RecipeBook` and `lots` is an iterable of `Lot`. Return a dict with
exactly two keys.

`"entries"` is a list with one dict per lot, in the order the lots were given.
Each entry has exactly these keys:

- `"lot"` — the lot's code
- `"primary"` — the recipe code of the nearest candidate for that lot
- `"strength"` — that candidate's strength, rounded to 4 decimal places
- `"delta"` — that candidate's delta, rounded to 4 decimal places
- `"alternates"` — the recipe codes of the candidates ranked after the primary,
  in rank order, keeping only those whose delta falls inside the tolerance band
  for the lot's substrate, and no more than `limit` of them

`"unmatched"` is a list of the codes of the lots that had no candidate at all,
in the order those lots were given.

Ranking, deltas and tolerance bands already mean something in this package, and
`substitution_plan` has to agree with them. A lot on cloth the book cannot be
projected onto has no candidates at all: its entry carries `None` for
`"primary"`, `"strength"` and `"delta"`, an empty list for `"alternates"`, and
its code shows up in `"unmatched"`.

An empty run gives back `{"entries": [], "unmatched": []}`.
'''

SPEC = dict(
    slug="dyehouse-substitution-plan",
    language="Python",
    mechanism="cache",
    category="dyehouse",
    tags=[
        "projection-table",
        "hoist-out-of-loop",
        "per-item-helper",
        "colour-matching",
        "bulk-operation",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "dyehouse/__init__.py": INIT_PY,
        "dyehouse/substrate.py": SUBSTRATE_PY,
        "dyehouse/recipes.py": RECIPES_PY,
        "dyehouse/gamut.py": GAMUT_PY,
        "dyehouse/tolerance.py": TOLERANCE_PY,
        "dyehouse/api.py": API_PY,
        "dyehouse/samples.py": SAMPLES_PY,
        "tests/__init__.py": "",
        "tests/test_recipes.py": TEST_RECIPES_PY,
        "tests/test_gamut.py": TEST_GAMUT_PY,
        "tests/test_api.py": TEST_API_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
