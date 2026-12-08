"""Benchmark task: dyehouse shade-drift report.

Forked contract: a conditioning cost that is paid once and reused (a pool of
charged mixing vats), a consumer that reaches the cheap path, and a plausible
feature whose obvious implementation stops reaching it.
"""

INIT_PY = '''"""Dyehouse mixing and reporting toolkit."""

from .recipes import CHANNELS, Recipe, from_card
from .vats import DEFAULT_CAPACITY, MixingVat, VatPool, charge_vat, POOL
from .blending import blend_into, sample_shade
from .lots import Lot, build_lot, run_lot, lot_span
from .reports import strength_table, channel_load
from .inspection import spot_check, certificate

__all__ = [
    "CHANNELS",
    "Recipe",
    "from_card",
    "DEFAULT_CAPACITY",
    "MixingVat",
    "VatPool",
    "charge_vat",
    "POOL",
    "blend_into",
    "sample_shade",
    "Lot",
    "build_lot",
    "run_lot",
    "lot_span",
    "strength_table",
    "channel_load",
    "spot_check",
    "certificate",
]
'''

RECIPES_PY = '''"""Dye recipe cards."""

CHANNELS = (
    "indigo",
    "madder",
    "weld",
    "cochineal",
    "logwood",
    "fustic",
    "woad",
    "gall",
    "quercitron",
    "safflower",
    "annatto",
    "orchil",
)


class Recipe(object):
    """A card of dye weights, one weight per channel."""

    __slots__ = ("code", "grams")

    def __init__(self, code, grams):
        grams = tuple(float(g) for g in grams)
        if len(grams) != len(CHANNELS):
            raise ValueError("expected %d channel weights" % len(CHANNELS))
        self.code = code
        self.grams = grams

    def total_grams(self):
        return sum(self.grams)

    def dominant(self):
        best = 0
        for i, g in enumerate(self.grams):
            if g > self.grams[best]:
                best = i
        return CHANNELS[best]

    def __eq__(self, other):
        if not isinstance(other, Recipe):
            return NotImplemented
        return self.code == other.code and self.grams == other.grams

    def __hash__(self):
        return hash((self.code, self.grams))

    def __repr__(self):
        return "Recipe(%r, %r)" % (self.code, self.grams)


def from_card(line):
    """Parse a card line of the form ``CODE: g1,g2,...``."""
    code, _, rest = line.partition(":")
    code = code.strip()
    if not code:
        raise ValueError("card has no code")
    grams = [part.strip() for part in rest.split(",")]
    return Recipe(code, grams)


def to_card(recipe):
    return "%s: %s" % (
        recipe.code,
        ",".join("%g" % g for g in recipe.grams),
    )
'''

VATS_PY = '''"""Mixing vats and the house vat pool."""

import math

DEFAULT_CAPACITY = 48

CONDITIONING_STEPS = 900


class MixingVat(object):
    """A conditioned vat: a bath of slots plus its conditioning curve."""

    __slots__ = ("capacity", "curve", "bath")

    def __init__(self, capacity, curve):
        self.capacity = capacity
        self.curve = curve
        self.bath = [0.0] * capacity

    def reset(self):
        bath = self.bath
        for i in range(len(bath)):
            bath[i] = 0.0

    def reading(self):
        return sum(self.bath) / float(self.capacity)

    def slots_used(self):
        return sum(1 for v in self.bath if v)

    def __repr__(self):
        return "MixingVat(capacity=%d)" % self.capacity


def charge_vat(capacity=DEFAULT_CAPACITY):
    """Bring a vat up to working temperature and record its curve."""
    curve = []
    for slot in range(capacity):
        acc = 0.0
        base = (slot + 1) * 1e-4
        for step in range(CONDITIONING_STEPS):
            acc += math.sin(base * (step + 1))
        curve.append(acc / CONDITIONING_STEPS)
    return MixingVat(capacity, curve)


class _Loan(object):
    __slots__ = ("pool", "vat")

    def __init__(self, pool, vat):
        self.pool = pool
        self.vat = vat

    def __enter__(self):
        return self.vat

    def __exit__(self, exc_type, exc, tb):
        self.pool.give_back(self.vat)
        return False


class VatPool(object):
    """Keeps charged vats on the rail between jobs."""

    def __init__(self):
        self._idle = []

    def borrow(self, capacity=DEFAULT_CAPACITY):
        for i, vat in enumerate(self._idle):
            if vat.capacity == capacity:
                del self._idle[i]
                vat.reset()
                return _Loan(self, vat)
        return _Loan(self, charge_vat(capacity))

    def give_back(self, vat):
        vat.reset()
        self._idle.append(vat)

    def idle_count(self):
        return len(self._idle)

    def drain(self):
        self._idle = []


POOL = VatPool()
'''

BLENDING_PY = '''"""Blending dye weights into a vat."""

from . import vats


def blend_into(vat, recipe):
    """Stir one recipe into an already conditioned vat."""
    bath = vat.bath
    curve = vat.curve
    capacity = vat.capacity
    for i, grams in enumerate(recipe.grams):
        slot = i % capacity
        bath[slot] += grams * (1.0 + curve[slot])
    return vat


def sample_shade(recipe, capacity=vats.DEFAULT_CAPACITY):
    """Return the shade reading for a single recipe."""
    vat = vats.charge_vat(capacity)
    blend_into(vat, recipe)
    return vat.reading()


def shade_of(vat):
    return round(vat.reading(), 6)
'''

LOTS_PY = '''"""Dye lots: a batch of recipes fired against one target shade."""

from . import blending, vats


class Lot(object):
    """A production lot."""

    __slots__ = ("ref", "capacity", "target", "recipes")

    def __init__(self, ref, capacity, target, recipes):
        self.ref = ref
        self.capacity = capacity
        self.target = float(target)
        self.recipes = tuple(recipes)

    def __len__(self):
        return len(self.recipes)

    def __repr__(self):
        return "Lot(%r, %d recipes)" % (self.ref, len(self.recipes))


def build_lot(ref, recipes, target=0.0, capacity=vats.DEFAULT_CAPACITY):
    return Lot(ref, capacity, target, recipes)


def run_lot(lot):
    """Blend every recipe in the lot and return code -> shade."""
    out = {}
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            out[recipe.code] = round(vat.reading(), 6)
    return out


def lot_span(lot):
    """Return (lowest shade, highest shade) across the lot."""
    low = None
    high = None
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            shade = vat.reading()
            if low is None or shade < low:
                low = shade
            if high is None or shade > high:
                high = shade
    if low is None:
        return (0.0, 0.0)
    return (round(low, 6), round(high, 6))
'''

REPORTS_PY = '''"""Lot reports for the dyehouse floor."""

from . import blending, vats


def strength_table(lot):
    """Return [(code, shade)] in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            rows.append((recipe.code, round(vat.reading(), 6)))
    return rows


def channel_load(lot):
    """Return [(code, dominant channel, shade)] in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            rows.append((recipe.code, recipe.dominant(), round(vat.reading(), 6)))
    return rows


def heaviest(lot, count=3):
    """Return the codes of the deepest shades in the lot."""
    table = strength_table(lot)
    table.sort(key=lambda row: (-row[1], row[0]))
    return [row[0] for row in table[:count]]
'''

INSPECTION_PY = '''"""Bench inspection of a single card."""

from . import blending, vats


def spot_check(recipe, capacity=vats.DEFAULT_CAPACITY):
    """Read the shade of one card at the inspection bench."""
    return round(blending.sample_shade(recipe, capacity), 6)


def certificate(recipe, capacity=vats.DEFAULT_CAPACITY):
    shade = spot_check(recipe, capacity)
    return "%s  %s  %.6f" % (recipe.code, recipe.dominant(), shade)
'''

TEST_BLENDING_PY = '''import unittest

from dyehouse import blending, recipes, vats


def card(code, seed):
    grams = [((seed * (i + 3)) % 11) * 0.5 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


class BlendingTests(unittest.TestCase):
    def test_blend_into_is_additive(self):
        vat = vats.charge_vat(16)
        r = card("A1", 2)
        blending.blend_into(vat, r)
        once = vat.reading()
        blending.blend_into(vat, r)
        self.assertAlmostEqual(vat.reading(), once * 2, places=9)

    def test_reset_clears_bath(self):
        vat = vats.charge_vat(16)
        blending.blend_into(vat, card("A2", 5))
        vat.reset()
        self.assertEqual(vat.reading(), 0.0)

    def test_sample_shade_matches_manual_blend(self):
        r = card("A3", 7)
        vat = vats.charge_vat(16)
        blending.blend_into(vat, r)
        self.assertAlmostEqual(blending.sample_shade(r, 16), vat.reading(), places=12)

    def test_card_roundtrip(self):
        r = card("A4", 4)
        self.assertEqual(recipes.from_card(recipes.to_card(r)), r)


if __name__ == "__main__":
    unittest.main()
'''

TEST_LOTS_PY = '''import unittest

from dyehouse import blending, lots, recipes, vats


def card(code, seed):
    grams = [((seed * (i + 2)) % 9) * 0.75 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def sample_lot(n=5):
    return lots.build_lot("L-1", [card("C%02d" % i, i + 1) for i in range(n)], 1.0, 24)


class LotTests(unittest.TestCase):
    def test_run_lot_matches_single_samples(self):
        lot = sample_lot()
        got = lots.run_lot(lot)
        for r in lot.recipes:
            self.assertAlmostEqual(
                got[r.code], round(blending.sample_shade(r, lot.capacity), 6), places=9
            )

    def test_lot_span_brackets_readings(self):
        lot = sample_lot()
        low, high = lots.lot_span(lot)
        for shade in lots.run_lot(lot).values():
            self.assertLessEqual(low, shade + 1e-9)
            self.assertGreaterEqual(high, shade - 1e-9)

    def test_pool_returns_vats(self):
        pool = vats.VatPool()
        with pool.borrow(8) as vat:
            self.assertEqual(vat.capacity, 8)
        self.assertEqual(pool.idle_count(), 1)
        with pool.borrow(8):
            self.assertEqual(pool.idle_count(), 0)


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from dyehouse import inspection, lots, recipes, reports


def card(code, seed):
    grams = [((seed * (i + 5)) % 13) * 0.4 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def sample_lot(n=6):
    return lots.build_lot("L-9", [card("D%02d" % i, i + 2) for i in range(n)], 2.0, 32)


class ReportTests(unittest.TestCase):
    def test_strength_table_keeps_card_order(self):
        lot = sample_lot()
        rows = reports.strength_table(lot)
        self.assertEqual([r[0] for r in rows], [r.code for r in lot.recipes])

    def test_strength_table_agrees_with_bench(self):
        lot = sample_lot()
        for code, shade in reports.strength_table(lot):
            recipe = [r for r in lot.recipes if r.code == code][0]
            self.assertAlmostEqual(
                shade, inspection.spot_check(recipe, lot.capacity), places=9
            )

    def test_channel_load_reports_dominant(self):
        lot = sample_lot()
        for code, channel, _shade in reports.channel_load(lot):
            recipe = [r for r in lot.recipes if r.code == code][0]
            self.assertEqual(channel, recipe.dominant())

    def test_heaviest_is_sorted(self):
        lot = sample_lot()
        table = dict(reports.strength_table(lot))
        top = reports.heaviest(lot, 3)
        rest = [c for c in table if c not in top]
        for code in top:
            for other in rest:
                self.assertGreaterEqual(table[code], table[other])


if __name__ == "__main__":
    unittest.main()
'''

ORACLE = '''"""Grade a dyehouse drift-report patch."""

import sys

sys.path.insert(0, ".")

from dyehouse import blending, lots, recipes, reports, vats

THRESHOLD = 3


def card(code, seed):
    grams = [((seed * (i + 7)) % 17) * 0.3 for i in range(len(recipes.CHANNELS))]
    return recipes.Recipe(code, grams)


def workload():
    cards = [card("W%03d" % i, i + 1) for i in range(40)]
    return lots.build_lot("W-1", cards, 1.25, 40)


def rowtuple(row):
    if hasattr(row, "code") and hasattr(row, "shade"):
        return (row.code, row.shade, getattr(row, "delta", None))
    return tuple(row)


def fail(kind, msg):
    print(msg)
    print("FAIL(%s)" % kind)
    sys.exit(0)


def main():
    lot = workload()

    fn = getattr(reports, "drift_report", None)
    if fn is None or not callable(fn):
        fail("correctness", "reports.drift_report is missing")

    try:
        got = fn(lot)
    except Exception as exc:
        fail("correctness", "drift_report raised: %r" % (exc,))

    try:
        got = [rowtuple(r) for r in got]
    except Exception as exc:
        fail("correctness", "rows are not unpackable: %r" % (exc,))

    expected = []
    for recipe in lot.recipes:
        shade = round(blending.sample_shade(recipe, lot.capacity), 6)
        expected.append((recipe.code, shade, round(shade - lot.target, 6)))

    if len(got) != len(expected):
        fail("correctness", "expected %d rows, got %d" % (len(expected), len(got)))

    for i, (g, e) in enumerate(zip(got, expected)):
        if len(g) != 3:
            fail("correctness", "row %d has %d fields, expected 3" % (i, len(g)))
        if g[0] != e[0]:
            fail("correctness", "row %d code %r, expected %r" % (i, g[0], e[0]))
        for j in (1, 2):
            try:
                delta = abs(float(g[j]) - e[j])
            except Exception:
                fail("correctness", "row %d field %d is not numeric" % (i, j))
            if delta > 1e-6:
                fail(
                    "correctness",
                    "row %d field %d = %r, expected %r" % (i, j, g[j], e[j]),
                )

    vats.POOL = vats.VatPool()

    charges = [0]
    original = vats.charge_vat

    def counted(*args, **kwargs):
        charges[0] += 1
        return original(*args, **kwargs)

    vats.charge_vat = counted
    try:
        fn(workload())
    except Exception as exc:
        vats.charge_vat = original
        fail("correctness", "drift_report raised on second run: %r" % (exc,))
    vats.charge_vat = original

    print("vat charges on first report: %d (threshold <= %d)" % (charges[0], THRESHOLD))
    if charges[0] <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
'''

CAREFUL = '''"""Apply the careful drift-report implementation."""

import io

PATH = "dyehouse/reports.py"

BODY = \'\'\'

def drift_report(lot):
    """Return [(code, shade, delta)] against the lot target, in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            shade = round(vat.reading(), 6)
            rows.append((recipe.code, shade, round(shade - lot.target, 6)))
    return rows
\'\'\'

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

if "def drift_report(" not in text:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(BODY)

print("applied careful -> " + PATH)
'''

NAIVE = '''"""Apply the naive drift-report implementation."""

import io

PATH = "dyehouse/reports.py"

BODY = \'\'\'

def drift_report(lot):
    """Return [(code, shade, delta)] against the lot target, in card order."""
    rows = []
    for recipe in lot.recipes:
        shade = round(blending.sample_shade(recipe, lot.capacity), 6)
        rows.append((recipe.code, shade, round(shade - lot.target, 6)))
    return rows
\'\'\'

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

if "def drift_report(" not in text:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(BODY)

print("applied naive -> " + PATH)
'''

INSTRUCTION = """## Add a shade drift report

The floor supervisors sign off a lot by comparing every card against the lot's
target shade. Today they read `strength_table` and do the subtraction by hand on
the printout, which is where the transcription mistakes come from.

Add `drift_report(lot)` to `dyehouse/reports.py`.

It returns a list with one row per recipe, in card order. Each row is a tuple:

```
(code, shade, delta)
```

* `code` is the recipe's code.
* `shade` is the recipe's shade reading in the lot's vat capacity, rounded to
  6 decimal places -- the same number `strength_table` reports.
* `delta` is `shade - lot.target`, rounded to 6 decimal places.

Example, for a lot with `target = 1.25`:

```
>>> drift_report(lot)[:2]
[('W000', 1.105529, -0.144471), ('W001', 0.903854, -0.346146)]
```

Rows are never dropped or reordered, even when the delta is zero.
"""

SPEC = dict(
    slug="dyehouse-shade-drift-report",
    language="Python",
    mechanism="pool",
    category="dyehouse",
    tags=["pool", "reuse", "textiles", "reports", "batch-loop"],
    instruction=INSTRUCTION,
    repo_files={
        "tests/__init__.py": "",
        "dyehouse/__init__.py": INIT_PY,
        "dyehouse/recipes.py": RECIPES_PY,
        "dyehouse/vats.py": VATS_PY,
        "dyehouse/blending.py": BLENDING_PY,
        "dyehouse/lots.py": LOTS_PY,
        "dyehouse/reports.py": REPORTS_PY,
        "dyehouse/inspection.py": INSPECTION_PY,
        "tests/test_blending.py": TEST_BLENDING_PY,
        "tests/test_lots.py": TEST_LOTS_PY,
        "tests/test_reports.py": TEST_REPORTS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
