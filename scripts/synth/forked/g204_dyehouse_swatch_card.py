"""Benchmark task: dyehouse / swatch-card run.

Forked contract (from psf/requests Session-vs-per-call-connection):
a preparation cost paid once per recipe and reused by a long-lived holder,
a one-line convenience helper that pays it fresh every time, and a feature
whose obvious implementation reaches for the helper.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''\
"""dyehouse -- small-lot textile dyeing planner.

Public surface:

    from dyehouse import Recipe, Swatch, Vat, dye_one
"""

from .bath import DEFAULT_LIQUOR_RATIO, Bath, prepare_bath
from .recipes import Recipe, Swatch
from .report import Dyed, RunReport
from .shortcuts import dye_one, shade_of
from .vat import Vat

__all__ = [
    "Bath",
    "DEFAULT_LIQUOR_RATIO",
    "Dyed",
    "Recipe",
    "RunReport",
    "Swatch",
    "Vat",
    "dye_one",
    "prepare_bath",
    "shade_of",
]

__version__ = "0.7.2"
'''

MORDANTS_PY = '''\
"""Mordant affinity table.

Values are taken from the house record book: (uptake, ionic weight, code).
The table is small but every dyestuff has to be scored against all of it,
because affinity is not monotonic in either column.
"""

MORDANT_TABLE = {
    "alum": (0.181, 3, "AL"),
    "alum-cream": (0.194, 4, "AC"),
    "chrome": (0.223, 5, "CR"),
    "chrome-acid": (0.241, 6, "CA"),
    "copper": (0.166, 4, "CU"),
    "copper-blue": (0.172, 5, "CB"),
    "iron": (0.204, 7, "FE"),
    "iron-liquor": (0.219, 8, "FL"),
    "tin": (0.157, 2, "SN"),
    "tin-crystal": (0.163, 3, "SC"),
    "tannin": (0.238, 9, "TA"),
    "tannin-gall": (0.247, 10, "TG"),
    "tannin-sumac": (0.252, 11, "TS"),
    "soda": (0.131, 2, "SO"),
    "soda-ash": (0.139, 3, "SA"),
    "lime": (0.148, 4, "LI"),
    "lime-slaked": (0.154, 5, "LS"),
    "urine-vat": (0.211, 6, "UV"),
    "bran": (0.126, 1, "BR"),
    "bran-sour": (0.133, 2, "BS"),
    "oxalic": (0.229, 7, "OX"),
    "oxalic-warm": (0.235, 8, "OW"),
    "salt": (0.118, 1, "SL"),
    "salt-glauber": (0.124, 2, "SG"),
}

MORDANT_ORDER = tuple(sorted(MORDANT_TABLE))


def affinity(dyestuff, mordant, liquor_ratio):
    """Score one dyestuff against one mordant at a given liquor ratio."""
    uptake, weight, _code = MORDANT_TABLE[mordant]
    seed = 0
    for position, letter in enumerate(dyestuff):
        seed = (seed * 31 + ord(letter) * (position + 1)) % 100003
    drift = (seed % (weight * 7 + 13)) / 100.0
    return round(uptake * (1.0 + drift) / (1.0 + liquor_ratio / 40.0), 6)


def best_mordant(dyestuff, liquor_ratio):
    """The mordant this dyestuff strikes hardest onto."""
    winner = None
    winning_score = -1.0
    for mordant in MORDANT_ORDER:
        score = affinity(dyestuff, mordant, liquor_ratio)
        if score > winning_score:
            winner = mordant
            winning_score = score
    return winner, winning_score
'''

RECIPES_PY = '''\
"""Recipes and swatches."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Recipe:
    """A named combination of dyestuffs."""

    name: str
    dyestuffs: tuple = field(default_factory=tuple)

    def __post_init__(self):
        if not self.dyestuffs:
            raise ValueError("a recipe needs at least one dyestuff")
        object.__setattr__(self, "dyestuffs", tuple(self.dyestuffs))

    @property
    def key(self):
        return "%s/%s" % (self.name, "+".join(self.dyestuffs))


@dataclass(frozen=True)
class Swatch:
    """A single piece of cloth going into a bath."""

    swatch_id: str
    recipe: Recipe
    depth: float = 1.0

    def __post_init__(self):
        if self.depth <= 0:
            raise ValueError("depth of shade must be positive")
'''

BATH_PY = '''\
"""Bath preparation.

A bath is the liquor a swatch is actually dipped into.  Preparing one means
scoring every dyestuff in the recipe against the whole mordant table and
laying the results down in strike order.
"""

from dataclasses import dataclass

from .mordants import MORDANT_TABLE, best_mordant

DEFAULT_LIQUOR_RATIO = 20.0


@dataclass(frozen=True)
class Bath:
    """A prepared, immutable bath.  Dipping does not exhaust it."""

    recipe_key: str
    liquor_ratio: float
    strikes: tuple

    def strike(self, depth):
        """Return (strength, shade) for a swatch dipped at ``depth``."""
        strength = 0.0
        letters = []
        for dyestuff, mordant, score in self.strikes:
            strength += score * depth * (1.0 + len(dyestuff) / 100.0)
            letters.append(MORDANT_TABLE[mordant][2])
        strength = round(strength, 6)
        tail = int(abs(strength) * 10000) % 4096
        return strength, "%s-%03X" % ("".join(letters), tail)


def prepare_bath(recipe, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Prepare the bath for ``recipe`` at ``liquor_ratio``."""
    strikes = []
    for dyestuff in recipe.dyestuffs:
        mordant, score = best_mordant(dyestuff, liquor_ratio)
        strikes.append((dyestuff, mordant, score))
    strikes.sort(key=lambda item: (-item[2], item[0]))
    return Bath(recipe.key, liquor_ratio, tuple(strikes))
'''

VAT_PY = '''\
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
'''

REPORT_PY = '''\
"""Result records."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Dyed:
    """The outcome of dipping one swatch."""

    swatch_id: str
    recipe_name: str
    shade: str
    strength: float
    liquor_ratio: float


@dataclass(frozen=True)
class RunReport:
    """What came off a run."""

    entries: tuple = field(default_factory=tuple)
    recipes: tuple = field(default_factory=tuple)

    def __post_init__(self):
        object.__setattr__(self, "entries", tuple(self.entries))
        object.__setattr__(self, "recipes", tuple(self.recipes))

    def __len__(self):
        return len(self.entries)

    def shades(self):
        return [entry.shade for entry in self.entries]

    def by_recipe(self, name):
        return [entry for entry in self.entries if entry.recipe_name == name]


def collate(entries):
    """Build a report from finished entries."""
    entries = tuple(entries)
    recipes = tuple(sorted({entry.recipe_name for entry in entries}))
    return RunReport(entries=entries, recipes=recipes)
'''

SHORTCUTS_PY = '''\
"""One-off helpers for when there is no run in progress."""

from .bath import DEFAULT_LIQUOR_RATIO
from .vat import Vat


def dye_one(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dip a single swatch and return its :class:`Dyed` record."""
    with Vat(liquor_ratio=liquor_ratio, label="one-off") as vat:
        return vat.dye(swatch)


def shade_of(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """The shade a swatch would come out at."""
    return dye_one(swatch, liquor_ratio=liquor_ratio).shade
'''

RUNS_PY = '''\
"""Run planning: the things the floor actually asks for."""

from .bath import DEFAULT_LIQUOR_RATIO
from .recipes import Swatch
from .report import collate
from .shortcuts import dye_one
from .vat import Vat


def run_lot(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dye a whole lot of swatches and report on it."""
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="lot") as vat:
        for swatch in swatches:
            entries.append(vat.dye(swatch))
    return collate(entries)


def run_ladder(recipe, depths, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Dye one recipe at a ladder of depths."""
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="ladder") as vat:
        for step, depth in enumerate(depths, start=1):
            swatch = Swatch("%s-L%d" % (recipe.name, step), recipe, depth)
            entries.append(vat.dye(swatch))
    return collate(entries)


def run_matched_pair(swatch, ratios):
    """Dye the same swatch down a list of liquor ratios."""
    entries = []
    for ratio in ratios:
        with Vat(liquor_ratio=ratio, label="pair") as vat:
            entries.append(vat.dye(swatch))
    return collate(entries)


def restrike(swatch, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    """Re-dip a swatch that came off the floor off-shade."""
    return dye_one(swatch, liquor_ratio=liquor_ratio)
'''

TESTS_PY = '''\
import unittest

from dyehouse import Recipe, Swatch, Vat, dye_one, prepare_bath, shade_of
from dyehouse.mordants import MORDANT_TABLE, best_mordant
from dyehouse.report import collate
from dyehouse.runs import restrike, run_ladder, run_lot, run_matched_pair

MADDER = Recipe("madder", ("madder-root", "weld"))
WOAD = Recipe("woad", ("woad-leaf",))
COCHINEAL = Recipe("cochineal", ("cochineal", "cream-of-tartar", "weld"))


class MordantTests(unittest.TestCase):
    def test_best_mordant_is_in_the_table(self):
        mordant, score = best_mordant("madder-root", 20.0)
        self.assertIn(mordant, MORDANT_TABLE)
        self.assertGreater(score, 0.0)

    def test_best_mordant_is_stable(self):
        self.assertEqual(best_mordant("weld", 20.0), best_mordant("weld", 20.0))


class BathTests(unittest.TestCase):
    def test_bath_is_not_exhausted_by_dipping(self):
        bath = prepare_bath(MADDER)
        self.assertEqual(bath.strike(1.0), bath.strike(1.0))

    def test_strikes_are_ordered(self):
        bath = prepare_bath(COCHINEAL)
        scores = [score for _d, _m, score in bath.strikes]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_liquor_ratio_changes_the_bath(self):
        self.assertNotEqual(prepare_bath(MADDER, 20.0), prepare_bath(MADDER, 5.0))


class VatTests(unittest.TestCase):
    def test_same_recipe_gets_the_same_bath(self):
        vat = Vat()
        self.assertIs(vat.bath_for(MADDER), vat.bath_for(MADDER))

    def test_standing_lists_recipes(self):
        vat = Vat()
        vat.bath_for(MADDER)
        vat.bath_for(WOAD)
        self.assertEqual(len(vat.standing()), 2)

    def test_drain_empties_the_stand(self):
        vat = Vat()
        vat.bath_for(MADDER)
        vat.drain()
        self.assertEqual(vat.standing(), [])

    def test_context_manager_drains(self):
        with Vat() as vat:
            vat.bath_for(WOAD)
        self.assertEqual(vat.standing(), [])

    def test_dye_records_the_swatch(self):
        entry = Vat().dye(Swatch("s1", MADDER, 1.0))
        self.assertEqual(entry.swatch_id, "s1")
        self.assertEqual(entry.recipe_name, "madder")
        self.assertTrue(entry.shade)


class ShortcutTests(unittest.TestCase):
    def test_dye_one_matches_a_vat(self):
        swatch = Swatch("s9", WOAD, 0.5)
        self.assertEqual(dye_one(swatch), Vat().dye(swatch))

    def test_shade_of(self):
        swatch = Swatch("s9", WOAD, 0.5)
        self.assertEqual(shade_of(swatch), dye_one(swatch).shade)


class RunTests(unittest.TestCase):
    def test_run_lot(self):
        swatches = [Swatch("a", MADDER), Swatch("b", WOAD), Swatch("c", MADDER, 2.0)]
        report = run_lot(swatches)
        self.assertEqual(len(report), 3)
        self.assertEqual(report.recipes, ("madder", "woad"))
        self.assertEqual(len(report.by_recipe("madder")), 2)

    def test_run_ladder(self):
        report = run_ladder(COCHINEAL, [0.5, 1.0, 2.0])
        self.assertEqual(len(report), 3)
        self.assertEqual(report.recipes, ("cochineal",))
        self.assertEqual(len(set(report.shades())), 3)

    def test_run_matched_pair(self):
        report = run_matched_pair(Swatch("p", MADDER), [5.0, 20.0])
        self.assertEqual(len(report), 2)
        self.assertNotEqual(report.entries[0].strength, report.entries[1].strength)

    def test_restrike_matches_the_lot(self):
        swatch = Swatch("r", COCHINEAL, 1.5)
        self.assertEqual(restrike(swatch), run_lot([swatch]).entries[0])

    def test_collate_is_sorted_and_unique(self):
        report = run_lot([Swatch("a", WOAD), Swatch("b", MADDER), Swatch("c", WOAD)])
        self.assertEqual(report.recipes, ("madder", "woad"))


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''\
# dyehouse

Small-lot dyeing planner for the sample room.

```python
from dyehouse import Recipe, Swatch
from dyehouse.runs import run_lot

madder = Recipe("madder", ("madder-root", "weld"))
report = run_lot([Swatch("a", madder), Swatch("b", madder, 2.0)])
print(report.shades())
```

Run the tests with:

```
python3 -m unittest discover -s tests -t .
```
'''

# --------------------------------------------------------------------------
# the feature request
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Add `run_swatch_card` to `dyehouse/runs.py`

Studios send us a **swatch card**: a short written list of the pieces they
want dipped, in the order they want to see them pinned to the card.  Today
the sample room types the card into a lot by hand.  We want one call that
takes the card and gives back the finished card.

Add to `dyehouse/runs.py`:

```python
def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    ...
```

Behaviour:

* `swatches` is any iterable of `Swatch` (the sample room hands us a
  generator as often as a list, so read it through once).
* Every swatch on the card is dipped at `liquor_ratio`, and the result is
  the same `Dyed` record the rest of the module produces for that swatch at
  that ratio.
* Return a `RunReport` built with `dyehouse.report.collate`, so `entries`
  is in card order and `recipes` is the sorted set of recipe names that
  appear on the card.
* An empty card gives back an empty report rather than raising.

A card normally repeats a small number of recipes down its length -- three
or four recipes shown at a run of different depths of shade -- so the same
recipe name will show up on many rows.
"""

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''#!/usr/bin/env python3
"""Careful reference: the card is dipped on one stand."""
import io, os

PATH = os.path.join("dyehouse", "runs.py")

BODY = """

def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    \"\"\"Dip a studio swatch card and report on it.\"\"\"
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="card") as vat:
        for swatch in swatches:
            entries.append(vat.dye(swatch))
    return collate(entries)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def run_swatch_card(" not in source:
    source = source.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful reference to " + PATH)
'''

NAIVE = r'''#!/usr/bin/env python3
"""Naive reference: correct, but each row of the card is dipped on its own."""
import io, os

PATH = os.path.join("dyehouse", "runs.py")

BODY = """

def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    \"\"\"Dip a studio swatch card and report on it.\"\"\"
    entries = []
    for swatch in swatches:
        entries.append(dye_one(swatch, liquor_ratio=liquor_ratio))
    return collate(entries)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def run_swatch_card(" not in source:
    source = source.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive reference to " + PATH)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''#!/usr/bin/env python3
"""Oracle for dyehouse-swatch-card.

Run from the repository root:  python3 oracle.py
"""
import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 6


def build_card():
    from dyehouse import Recipe, Swatch

    recipes = [
        Recipe("madder", ("madder-root", "weld")),
        Recipe("woad", ("woad-leaf", "bran")),
        Recipe("cochineal", ("cochineal", "cream-of-tartar", "weld")),
    ]
    depths = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0]
    card = []
    for step, depth in enumerate(depths):
        for recipe in recipes:
            card.append(Swatch("%s-%d" % (recipe.name, step), recipe, depth))
    return card


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import dyehouse
        import dyehouse.bath
        import dyehouse.vat
        from dyehouse import Vat
        from dyehouse.report import RunReport
        import dyehouse.runs as runs
    except Exception:
        traceback.print_exc()
        fail("correctness", "package did not import")

    if not hasattr(runs, "run_swatch_card"):
        fail("correctness", "dyehouse.runs.run_swatch_card is missing")

    card = build_card()

    # ---- functional gate -------------------------------------------------
    reference_vat = Vat(liquor_ratio=20.0)
    expected = [reference_vat.dye(swatch) for swatch in card]
    expected_recipes = tuple(sorted({e.recipe_name for e in expected}))

    try:
        report = runs.run_swatch_card(card)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on a plain list")

    if not isinstance(report, RunReport):
        fail("correctness", "expected a RunReport, got %r" % type(report))
    if list(report.entries) != expected:
        fail("correctness", "entries do not match the per-swatch results in card order")
    if tuple(report.recipes) != expected_recipes:
        fail("correctness", "recipes should be %r, got %r" % (expected_recipes, tuple(report.recipes)))

    try:
        from_generator = runs.run_swatch_card(swatch for swatch in card)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on a generator")
    if list(from_generator.entries) != expected:
        fail("correctness", "generator input gave different entries")

    try:
        empty = runs.run_swatch_card([])
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on an empty card")
    if len(empty.entries) != 0 or len(empty.recipes) != 0:
        fail("correctness", "an empty card should give an empty report")

    ratio_vat = Vat(liquor_ratio=7.5)
    expected_ratio = [ratio_vat.dye(swatch) for swatch in card]
    try:
        at_ratio = runs.run_swatch_card(card, liquor_ratio=7.5)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised with liquor_ratio=7.5")
    if list(at_ratio.entries) != expected_ratio:
        fail("correctness", "liquor_ratio was not honoured")

    # ---- cost gate -------------------------------------------------------
    # Instrumented from outside the package: wrap prepare_bath everywhere it
    # is bound, then run one fresh card and count.
    counter = {"n": 0}
    originals = {}
    for module in (dyehouse.bath, dyehouse.vat, dyehouse, runs):
        target = getattr(module, "prepare_bath", None)
        if target is None:
            continue
        originals[module] = target

    base = dyehouse.bath.prepare_bath

    def counting(*args, **kwargs):
        counter["n"] += 1
        return base(*args, **kwargs)

    for module in originals:
        setattr(module, "prepare_bath", counting)
    try:
        fresh_card = build_card()
        runs.run_swatch_card(fresh_card)
    finally:
        for module, target in originals.items():
            setattr(module, "prepare_bath", target)

    observed = counter["n"]
    print("bath preparations on a %d-row card (3 recipes): %d" % (len(card), observed))
    print("threshold: <= %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="dyehouse-swatch-card",
    language="Python",
    mechanism="pool",
    category="dyehouse",
    tags=["pool", "reuse", "textile", "dyeing", "batch-run", "python"],
    instruction=INSTRUCTION,
    repo_files={
        "dyehouse/__init__.py": INIT_PY,
        "dyehouse/mordants.py": MORDANTS_PY,
        "dyehouse/recipes.py": RECIPES_PY,
        "dyehouse/bath.py": BATH_PY,
        "dyehouse/vat.py": VAT_PY,
        "dyehouse/report.py": REPORT_PY,
        "dyehouse/shortcuts.py": SHORTCUTS_PY,
        "dyehouse/runs.py": RUNS_PY,
        "tests/__init__.py": "",
        "tests/test_dyehouse.py": TESTS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
