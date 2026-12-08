"""Benchmark task: dyehouse-swatch-card.

Forked contract: an expensive resource that is charged once and reused across a
batch, a convenience helper that charges a fresh one per item, and a feature whose
obvious implementation reaches the helper.
"""

# --------------------------------------------------------------------------- repo

INIT_PY = '''"""dyeworks -- floor control for a commission dyehouse."""

from .pigments import UnknownShade, known_shades, liquor_for, target_for, tolerance_for
from .skeins import Skein, UnknownFibre, known_fibres, uptake
from .orders import Order, Result
from .bath import ChargedLiquor, DyeBath, DyeHouse, charge_vessel, open_bath
from .api import dip
from .lab import quick_check
from .runs import dye_lot, finish_lot, strike_off
from .reports import shade_totals

__all__ = [
    "UnknownShade",
    "known_shades",
    "liquor_for",
    "target_for",
    "tolerance_for",
    "Skein",
    "UnknownFibre",
    "known_fibres",
    "uptake",
    "Order",
    "Result",
    "ChargedLiquor",
    "DyeBath",
    "DyeHouse",
    "charge_vessel",
    "open_bath",
    "dip",
    "quick_check",
    "dye_lot",
    "finish_lot",
    "strike_off",
    "shade_totals",
]
'''

PIGMENTS_PY = '''"""The shade book: liquor recipes, targets and mill tolerances."""


class UnknownShade(KeyError):
    """Raised when a shade is not in the shade book."""


class Recipe(object):
    """A dosing schedule for one shade."""

    __slots__ = ("shade", "doses", "target", "tolerance")

    def __init__(self, shade, doses, target, tolerance):
        self.shade = shade
        self.doses = tuple(doses)
        self.target = target
        self.tolerance = tolerance

    def __repr__(self):
        return "Recipe(%r, %r)" % (self.shade, self.doses)


_SHADE_BOOK = {
    "madder": Recipe("madder", (4.5, 1.25, 0.8), 5.6, 0.9),
    "weld": Recipe("weld", (3.0, 2.4, 0.55), 4.1, 0.7),
    "woad": Recipe("woad", (6.2, 0.9, 1.7), 7.4, 1.1),
    "cochineal": Recipe("cochineal", (5.1, 3.3, 0.4), 6.5, 0.8),
    "walnut": Recipe("walnut", (2.2, 1.1, 0.95), 3.0, 0.6),
}


def liquor_for(shade):
    """Return the recipe for *shade*."""
    try:
        return _SHADE_BOOK[shade]
    except KeyError:
        raise UnknownShade(shade) from None


def target_for(shade):
    """Return the mill target reading for *shade*."""
    return liquor_for(shade).target


def tolerance_for(shade):
    """Return the accepted spread around the target for *shade*."""
    return liquor_for(shade).tolerance


def known_shades():
    """Return every shade in the book, sorted."""
    return tuple(sorted(_SHADE_BOOK))
'''

SKEINS_PY = '''"""Greige goods waiting on the floor."""

from collections import namedtuple

Skein = namedtuple("Skein", "label fibre weight")


class UnknownFibre(KeyError):
    """Raised when a fibre has no published uptake factor."""


_UPTAKE = {
    "wool": 1.18,
    "silk": 0.94,
    "linen": 0.71,
    "cotton": 0.83,
}


def uptake(fibre):
    """Return the uptake factor for *fibre*."""
    try:
        return _UPTAKE[fibre]
    except KeyError:
        raise UnknownFibre(fibre) from None


def known_fibres():
    """Return every fibre with a published uptake factor, sorted."""
    return tuple(sorted(_UPTAKE))
'''

ORDERS_PY = '''"""Work tickets moving across the floor."""

from collections import namedtuple

Order = namedtuple("Order", "ticket shade skein")
Result = namedtuple("Result", "ticket shade reading")


def tickets(orders):
    """Return the ticket numbers of *orders*, in order."""
    return [order.ticket for order in orders]


def shades_used(orders):
    """Return the distinct shades called for by *orders*, sorted."""
    return tuple(sorted({order.shade for order in orders}))
'''

BATH_PY = '''"""Vessels: charging liquor, and the floor that holds charged vessels."""

from .pigments import liquor_for
from .skeins import uptake

_CIRCULATIONS = 400


class ChargedLiquor(object):
    """Liquor that has been dosed, brought up and circulated to equilibrium."""

    __slots__ = ("shade", "strength", "passes")

    def __init__(self, shade, strength, passes):
        self.shade = shade
        self.strength = strength
        self.passes = passes

    def __repr__(self):
        return "ChargedLiquor(%r, %.4f)" % (self.shade, self.strength)


def charge_vessel(shade):
    """Dose a vessel for *shade* and circulate it until the liquor settles."""
    recipe = liquor_for(shade)
    strength = 0.0
    passes = 0
    for dose in recipe.doses:
        for _ in range(_CIRCULATIONS):
            strength += (dose - strength) * 0.01
            passes += 1
        strength += dose * 0.11
    return ChargedLiquor(shade, strength, passes)


class DyeBath(object):
    """A vessel holding charged liquor, ready to take goods."""

    __slots__ = ("liquor",)

    def __init__(self, liquor):
        self.liquor = liquor

    @property
    def shade(self):
        return self.liquor.shade

    def immerse(self, skein):
        """Immerse *skein* and read the shade off the wet goods."""
        return self.liquor.strength * uptake(skein.fibre) + skein.weight * 0.002

    def __repr__(self):
        return "DyeBath(%r)" % (self.liquor.shade,)


class DyeHouse(object):
    """The floor. Vessels stay charged and take goods as they come."""

    def __init__(self):
        self._floor = {}

    def acquire(self, shade):
        """Return the floor vessel holding *shade*."""
        bath = self._floor.get(shade)
        if bath is None:
            bath = DyeBath(charge_vessel(shade))
            self._floor[shade] = bath
        return bath

    def shades_on_floor(self):
        """Return the shades currently standing on the floor, sorted."""
        return tuple(sorted(self._floor))

    def drain(self):
        """Drain every vessel on the floor."""
        self._floor.clear()


def open_bath(shade):
    """Open a standalone vessel charged for *shade*."""
    return DyeBath(charge_vessel(shade))
'''

API_PY = '''"""Shorthand for one-off work that never books floor time."""

from .bath import open_bath


def dip(shade, skein):
    """Dye a single skein and return its reading."""
    return open_bath(shade).immerse(skein)
'''

LAB_PY = '''"""Bench work: single skeins checked away from the floor."""

from .api import dip
from .pigments import target_for, tolerance_for


def quick_check(shade, skein):
    """Return True when a bench skein lands inside the shade tolerance."""
    reading = dip(shade, skein)
    return abs(reading - target_for(shade)) <= tolerance_for(shade)


def bench_reading(shade, skein):
    """Return the bench reading for one skein, rounded the way the lab books it."""
    return round(dip(shade, skein), 3)
'''

RUNS_PY = '''"""Production runs on the dye floor."""

from .orders import Result
from .pigments import target_for, tolerance_for


def dye_lot(house, orders):
    """Dye every order in the lot and return one result per order."""
    results = []
    for order in orders:
        bath = house.acquire(order.shade)
        reading = round(bath.immerse(order.skein), 3)
        results.append(Result(order.ticket, order.shade, reading))
    return results


def finish_lot(house, orders):
    """Dye the lot and keep only the orders that land inside tolerance."""
    kept = []
    for order in orders:
        bath = house.acquire(order.shade)
        reading = round(bath.immerse(order.skein), 3)
        if abs(reading - target_for(order.shade)) <= tolerance_for(order.shade):
            kept.append(Result(order.ticket, order.shade, reading))
    return kept


def strike_off(house, order):
    """Pull a single strike-off from the floor before committing the lot."""
    bath = house.acquire(order.shade)
    return Result(order.ticket, order.shade, round(bath.immerse(order.skein), 3))
'''

REPORTS_PY = '''"""Reports the floor manager runs at the end of a shift."""

from .runs import dye_lot


def shade_totals(house, orders):
    """Return count, low and high reading per shade for a finished lot."""
    buckets = {}
    for result in dye_lot(house, orders):
        buckets.setdefault(result.shade, []).append(result.reading)
    return {
        shade: {
            "count": len(readings),
            "low": round(min(readings), 3),
            "high": round(max(readings), 3),
        }
        for shade, readings in sorted(buckets.items())
    }


def off_target(house, orders):
    """Return the tickets whose reading missed the shade target."""
    from .pigments import target_for, tolerance_for

    missed = []
    for result in dye_lot(house, orders):
        if abs(result.reading - target_for(result.shade)) > tolerance_for(result.shade):
            missed.append(result.ticket)
    return missed
'''

TESTS_INIT = ''

TEST_PIGMENTS = '''import unittest

from dyeworks.pigments import (
    UnknownShade,
    known_shades,
    liquor_for,
    target_for,
    tolerance_for,
)


class ShadeBookTests(unittest.TestCase):
    def test_known_shades_sorted(self):
        self.assertEqual(known_shades()[0], "cochineal")
        self.assertIn("woad", known_shades())

    def test_recipe_lookup(self):
        self.assertEqual(liquor_for("weld").doses, (3.0, 2.4, 0.55))

    def test_target_and_tolerance(self):
        self.assertAlmostEqual(target_for("madder"), 5.6)
        self.assertAlmostEqual(tolerance_for("madder"), 0.9)

    def test_unknown_shade(self):
        with self.assertRaises(UnknownShade):
            liquor_for("puce")


if __name__ == "__main__":
    unittest.main()
'''

TEST_BATH = '''import unittest

from dyeworks.bath import DyeBath, DyeHouse, charge_vessel, open_bath
from dyeworks.skeins import Skein


class ChargeTests(unittest.TestCase):
    def test_charge_is_deterministic(self):
        a = charge_vessel("woad")
        b = charge_vessel("woad")
        self.assertAlmostEqual(a.strength, b.strength)
        self.assertEqual(a.passes, b.passes)

    def test_reading_matches_between_vessels(self):
        skein = Skein("s1", "wool", 240.0)
        floor = DyeHouse()
        self.assertAlmostEqual(
            floor.acquire("madder").immerse(skein),
            open_bath("madder").immerse(skein),
        )


class FloorTests(unittest.TestCase):
    def test_floor_holds_one_vessel_per_shade(self):
        floor = DyeHouse()
        first = floor.acquire("weld")
        second = floor.acquire("weld")
        self.assertIs(first, second)
        self.assertEqual(floor.shades_on_floor(), ("weld",))

    def test_drain(self):
        floor = DyeHouse()
        floor.acquire("walnut")
        floor.drain()
        self.assertEqual(floor.shades_on_floor(), ())

    def test_bath_repr(self):
        self.assertEqual(repr(DyeBath(charge_vessel("weld"))), "DyeBath('weld')")


if __name__ == "__main__":
    unittest.main()
'''

TEST_RUNS = '''import unittest

from dyeworks.bath import DyeHouse
from dyeworks.orders import Order, shades_used, tickets
from dyeworks.reports import off_target, shade_totals
from dyeworks.runs import dye_lot, finish_lot, strike_off
from dyeworks.skeins import Skein

LOT = [
    Order(1001, "madder", Skein("a", "wool", 200.0)),
    Order(1002, "weld", Skein("b", "silk", 150.0)),
    Order(1003, "madder", Skein("c", "linen", 310.0)),
    Order(1004, "woad", Skein("d", "cotton", 260.0)),
]


class RunTests(unittest.TestCase):
    def test_dye_lot_preserves_order(self):
        results = dye_lot(DyeHouse(), LOT)
        self.assertEqual([r.ticket for r in results], tickets(LOT))

    def test_dye_lot_readings_are_rounded(self):
        for result in dye_lot(DyeHouse(), LOT):
            self.assertEqual(result.reading, round(result.reading, 3))

    def test_strike_off_agrees_with_lot(self):
        floor = DyeHouse()
        lot = dye_lot(floor, LOT)
        single = strike_off(DyeHouse(), LOT[2])
        self.assertEqual(single, lot[2])

    def test_finish_lot_is_a_subset(self):
        floor = DyeHouse()
        kept = finish_lot(floor, LOT)
        every = dye_lot(DyeHouse(), LOT)
        self.assertTrue(set(kept).issubset(set(every)))

    def test_shades_used(self):
        self.assertEqual(shades_used(LOT), ("madder", "weld", "woad"))


class ReportTests(unittest.TestCase):
    def test_shade_totals(self):
        totals = shade_totals(DyeHouse(), LOT)
        self.assertEqual(totals["madder"]["count"], 2)
        self.assertLessEqual(totals["madder"]["low"], totals["madder"]["high"])

    def test_off_target_returns_tickets(self):
        for ticket in off_target(DyeHouse(), LOT):
            self.assertIn(ticket, tickets(LOT))


if __name__ == "__main__":
    unittest.main()
'''

TEST_LAB = '''import unittest

from dyeworks.lab import bench_reading, quick_check
from dyeworks.skeins import Skein, UnknownFibre, known_fibres, uptake


class LabTests(unittest.TestCase):
    def test_quick_check_returns_bool(self):
        self.assertIsInstance(quick_check("walnut", Skein("x", "linen", 120.0)), bool)

    def test_bench_reading_rounds(self):
        value = bench_reading("cochineal", Skein("y", "silk", 90.0))
        self.assertEqual(value, round(value, 3))

    def test_uptake_table(self):
        self.assertEqual(known_fibres(), ("cotton", "linen", "silk", "wool"))
        self.assertAlmostEqual(uptake("wool"), 1.18)

    def test_unknown_fibre(self):
        with self.assertRaises(UnknownFibre):
            uptake("hemp")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES = {
    "dyeworks/__init__.py": INIT_PY,
    "dyeworks/pigments.py": PIGMENTS_PY,
    "dyeworks/skeins.py": SKEINS_PY,
    "dyeworks/orders.py": ORDERS_PY,
    "dyeworks/bath.py": BATH_PY,
    "dyeworks/api.py": API_PY,
    "dyeworks/lab.py": LAB_PY,
    "dyeworks/runs.py": RUNS_PY,
    "dyeworks/reports.py": REPORTS_PY,
    "tests/__init__.py": TESTS_INIT,
    "tests/test_pigments.py": TEST_PIGMENTS,
    "tests/test_bath.py": TEST_BATH,
    "tests/test_runs.py": TEST_RUNS,
    "tests/test_lab.py": TEST_LAB,
}

# --------------------------------------------------------------------- instruction

INSTRUCTION = '''# Swatch cards for a lot

Sales sends the customer a swatch card before a lot ships. Today the floor manager
reads the numbers off `shade_totals` and retypes them, which is how the wrong ticket
number ended up on the last card.

Add `swatch_card(orders)` to `dyeworks/runs.py`.

`orders` is a sequence of `dyeworks.orders.Order`. The function takes no other
argument. It returns a dict with exactly two keys:

* `"rows"` -- a list with one entry per order, in the order the orders were given.
  Each entry is a dict:

  * `"ticket"` -- the order's ticket
  * `"shade"` -- the order's shade
  * `"reading"` -- the reading for that order's skein in that shade, rounded to three
    decimal places the same way `dye_lot` rounds it
  * `"within_tolerance"` -- `True` when the reading is no further from
    `target_for(shade)` than `tolerance_for(shade)` allows, otherwise `False`

* `"ladder"` -- a dict keyed by shade, covering only the shades that appear in
  `orders`. Each value is a dict with `"count"` (how many orders called for that
  shade), `"low"` and `"high"` (the smallest and largest reading recorded for that
  shade, each rounded to three decimal places).

An empty `orders` gives `{"rows": [], "ladder": {}}`.

A shade that is not in the shade book must raise `UnknownShade`, as it does
everywhere else in the package.

Leave the existing tests passing.
'''

# ------------------------------------------------------------------- references

_FEATURE_CAREFUL = '''

def swatch_card(orders):
    """Build the swatch card sales sends out with a lot."""
    floor = DyeHouse()
    rows = []
    ladder = {}
    for order in orders:
        bath = floor.acquire(order.shade)
        reading = round(bath.immerse(order.skein), 3)
        rows.append(
            {
                "ticket": order.ticket,
                "shade": order.shade,
                "reading": reading,
                "within_tolerance": (
                    abs(reading - target_for(order.shade)) <= tolerance_for(order.shade)
                ),
            }
        )
        ladder.setdefault(order.shade, []).append(reading)
    return {
        "rows": rows,
        "ladder": {
            shade: {
                "count": len(readings),
                "low": round(min(readings), 3),
                "high": round(max(readings), 3),
            }
            for shade, readings in sorted(ladder.items())
        },
    }
'''

_FEATURE_NAIVE = '''

def swatch_card(orders):
    """Build the swatch card sales sends out with a lot."""
    rows = []
    ladder = {}
    for order in orders:
        reading = round(dip(order.shade, order.skein), 3)
        rows.append(
            {
                "ticket": order.ticket,
                "shade": order.shade,
                "reading": reading,
                "within_tolerance": (
                    abs(reading - target_for(order.shade)) <= tolerance_for(order.shade)
                ),
            }
        )
        ladder.setdefault(order.shade, []).append(reading)
    return {
        "rows": rows,
        "ladder": {
            shade: {
                "count": len(readings),
                "low": round(min(readings), 3),
                "high": round(max(readings), 3),
            }
            for shade, readings in sorted(ladder.items())
        },
    }
'''

_APPLY = '''import os

PATH = os.path.join("dyeworks", "runs.py")
ANCHOR = "from .orders import Result"

src = open(PATH).read()
if IMPORT_LINE not in src:
    src = src.replace(ANCHOR, IMPORT_LINE + "\\n" + ANCHOR, 1)
if "def swatch_card(" not in src:
    src = src.rstrip("\\n") + "\\n" + FEATURE
open(PATH, "w").write(src)
print("applied " + PATH)
'''

CAREFUL = (
    "IMPORT_LINE = %r\n" % "from .bath import DyeHouse"
    + "FEATURE = %r\n" % _FEATURE_CAREFUL
    + _APPLY
)

NAIVE = (
    "IMPORT_LINE = %r\n" % "from .api import dip"
    + "FEATURE = %r\n" % _FEATURE_NAIVE
    + _APPLY
)

# ------------------------------------------------------------------------ oracle

ORACLE = '''"""Grader for dyehouse-swatch-card. Run with python3 from the repo root."""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 6


def fail(kind, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(0)


try:
    from dyeworks import bath as bath_mod
    from dyeworks import runs as runs_mod
    from dyeworks.orders import Order
    from dyeworks.pigments import UnknownShade, target_for, tolerance_for
    from dyeworks.skeins import Skein
except Exception:
    fail("correctness", traceback.format_exc())

# instrumentation, from outside the package
_charges = [0]
_real_charge = bath_mod.charge_vessel


def _counted(shade):
    _charges[0] += 1
    return _real_charge(shade)


bath_mod.charge_vessel = _counted

swatch_card = getattr(runs_mod, "swatch_card", None)
if not callable(swatch_card):
    fail("correctness", "dyeworks.runs.swatch_card is missing")

FIBRES = ("wool", "silk", "linen", "cotton")
SHADES = ("madder", "weld", "woad")


def make_orders(n):
    out = []
    for i in range(n):
        shade = SHADES[i % len(SHADES)]
        fibre = FIBRES[i % len(FIBRES)]
        out.append(
            Order(4000 + i, shade, Skein("sk%d" % i, fibre, 100.0 + 7.5 * i))
        )
    return out


def reference(orders):
    rows = []
    ladder = {}
    for order in orders:
        bath = bath_mod.DyeBath(_real_charge(order.shade))
        reading = round(bath.immerse(order.skein), 3)
        rows.append(
            {
                "ticket": order.ticket,
                "shade": order.shade,
                "reading": reading,
                "within_tolerance": (
                    abs(reading - target_for(order.shade)) <= tolerance_for(order.shade)
                ),
            }
        )
        ladder.setdefault(order.shade, []).append(reading)
    return {
        "rows": rows,
        "ladder": {
            shade: {
                "count": len(readings),
                "low": round(min(readings), 3),
                "high": round(max(readings), 3),
            }
            for shade, readings in ladder.items()
        },
    }


# ---------------------------------------------------------------- functional gate
gate = make_orders(7)
try:
    got = swatch_card(gate)
except Exception:
    fail("correctness", traceback.format_exc())

want = reference(gate)
if not isinstance(got, dict) or set(got) != {"rows", "ladder"}:
    fail("correctness", "expected a dict with keys rows and ladder, got %r" % (got,))
if got["rows"] != want["rows"]:
    fail("correctness", "rows mismatch\\n got %r\\nwant %r" % (got["rows"], want["rows"]))
if got["ladder"] != want["ladder"]:
    fail(
        "correctness",
        "ladder mismatch\\n got %r\\nwant %r" % (got["ladder"], want["ladder"]),
    )

try:
    empty = swatch_card([])
except Exception:
    fail("correctness", traceback.format_exc())
if empty != {"rows": [], "ladder": {}}:
    fail("correctness", "empty lot gave %r" % (empty,))

try:
    swatch_card([Order(9999, "puce", Skein("z", "wool", 100.0))])
except UnknownShade:
    pass
except Exception:
    fail("correctness", "unknown shade raised the wrong error\\n" + traceback.format_exc())
else:
    fail("correctness", "unknown shade did not raise UnknownShade")

# regression tests of the package must still hold
try:
    from dyeworks.bath import DyeHouse
    from dyeworks.runs import dye_lot

    lot = make_orders(4)
    if [r.reading for r in dye_lot(DyeHouse(), lot)] != [
        row["reading"] for row in swatch_card(lot)["rows"]
    ]:
        fail("correctness", "swatch readings disagree with dye_lot")
except Exception:
    fail("correctness", traceback.format_exc())

# ----------------------------------------------------------------- measured usage
workload = make_orders(30)
_charges[0] = 0
try:
    swatch_card(workload)
except Exception:
    fail("correctness", traceback.format_exc())
observed = _charges[0]

print("orders=%d distinct_shades=%d" % (len(workload), len(SHADES)))
print("vessel charges observed: %d (threshold <= %d)" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

# --------------------------------------------------------------------------- spec

SPEC = dict(
    slug="dyehouse-swatch-card",
    language="Python",
    mechanism="pool",
    category="dyehouse",
    tags=["pool", "reuse", "textiles", "batch", "resource"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
