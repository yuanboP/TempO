"""Benchmark task: kilnworks inversion report.

Forked contract (from a stream that reuses its internal buffer):
a per-minute firing curve is expanded once when a Firing is constructed and
reused by every method on it.  The new feature must reach that already-expanded
curve; the obvious route is the one-line module helper `query.crossing_minute`,
which re-expands the curve on every call.
"""

REPO_INIT = '''"""kilnworks -- firing schedules for a small production pottery."""

from .recipes import Recipe, Segment, bisque_recipe, glaze_recipe, lustre_recipe
from .firing import Firing
from .wares import Ware

__all__ = [
    "Recipe",
    "Segment",
    "Firing",
    "Ware",
    "bisque_recipe",
    "glaze_recipe",
    "lustre_recipe",
]
'''

REPO_RECIPES = '''"""Firing recipes: an ordered run of ramp/hold segments."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    """One ramp to `target_c` at `rate_c_per_hour`, then a hold."""

    label: str
    target_c: int
    rate_c_per_hour: int
    hold_minutes: int


@dataclass(frozen=True)
class Recipe:
    """A named schedule.

    `settle_minutes` is the dead time between ignition and the first ramp:
    the elements are on but the chamber has not started climbing yet, so it is
    added to any minute quoted from ignition.
    """

    name: str
    start_c: int
    settle_minutes: int
    segments: tuple

    def top_target(self):
        return max(seg.target_c for seg in self.segments)


def bisque_recipe():
    return Recipe(
        name="bisque-04",
        start_c=18,
        settle_minutes=25,
        segments=(
            Segment("candle", 120, 40, 60),
            Segment("burnout", 620, 90, 20),
            Segment("body", 1060, 120, 15),
            Segment("drop", 700, 100, 0),
        ),
    )


def glaze_recipe():
    return Recipe(
        name="glaze-6",
        start_c=18,
        settle_minutes=40,
        segments=(
            Segment("preheat", 150, 60, 30),
            Segment("ramp", 700, 110, 0),
            Segment("climb", 1120, 130, 20),
            Segment("cool", 760, 90, 45),
            Segment("anneal", 540, 30, 60),
        ),
    )


def lustre_recipe():
    return Recipe(
        name="lustre-018",
        start_c=18,
        settle_minutes=15,
        segments=(
            Segment("dry", 130, 50, 20),
            Segment("burn", 480, 80, 10),
            Segment("gild", 720, 60, 30),
        ),
    )
'''

REPO_CURVES = '''"""Per-minute temperature traces and the readings taken from them."""

MAX_MINUTES = 60 * 96


def expand_curve(recipe):
    """Minute-by-minute chamber temperature for `recipe`, from first ramp."""
    trace = []
    temp = float(recipe.start_c)
    for seg in recipe.segments:
        per_minute = seg.rate_c_per_hour / 60.0
        if per_minute <= 0:
            temp = float(seg.target_c)
        elif seg.target_c >= temp:
            while temp < seg.target_c and len(trace) < MAX_MINUTES:
                temp = min(float(seg.target_c), temp + per_minute)
                trace.append(round(temp, 4))
        else:
            while temp > seg.target_c and len(trace) < MAX_MINUTES:
                temp = max(float(seg.target_c), temp - per_minute)
                trace.append(round(temp, 4))
        for _ in range(seg.hold_minutes):
            if len(trace) >= MAX_MINUTES:
                break
            trace.append(round(temp, 4))
    return tuple(trace)


def first_at(trace, celsius):
    """Index of the first minute at or above `celsius`, else None."""
    for index, reading in enumerate(trace):
        if reading >= celsius:
            return index
    return None


def peak_of(trace):
    return max(trace) if trace else None


def minutes_above(trace, celsius):
    return sum(1 for reading in trace if reading >= celsius)


def reading_at(trace, minute):
    if minute < 0 or minute >= len(trace):
        return None
    return trace[minute]
'''

REPO_QUERY = '''"""One-off questions about a recipe, asked without booking a firing."""

from . import curves


def crossing_minute(recipe, celsius):
    """Minute from ignition at which a firing of `recipe` first hits `celsius`."""
    trace = curves.expand_curve(recipe)
    index = curves.first_at(trace, celsius)
    if index is None:
        return None
    return index + recipe.settle_minutes


def peak_celsius(recipe):
    return curves.peak_of(curves.expand_curve(recipe))


def soak_minutes(recipe, celsius):
    return curves.minutes_above(curves.expand_curve(recipe), celsius)


def run_minutes(recipe):
    return len(curves.expand_curve(recipe)) + recipe.settle_minutes
'''

REPO_FIRING = '''"""A booked firing: one recipe, one chamber load."""

from . import curves


class Firing:
    """A scheduled run of `recipe`.

    The trace is expanded when the firing is booked and every reading taken
    off the firing is read from it.
    """

    def __init__(self, recipe, ref="", shelves=4):
        self.recipe = recipe
        self.ref = ref
        self.shelves = shelves
        self._trace = curves.expand_curve(recipe)

    @property
    def trace(self):
        return self._trace

    def total_minutes(self):
        return len(self._trace) + self.recipe.settle_minutes

    def peak_celsius(self):
        return curves.peak_of(self._trace)

    def temperature_at(self, minute):
        return curves.reading_at(self._trace, minute - self.recipe.settle_minutes)

    def soak_minutes(self, celsius):
        return curves.minutes_above(self._trace, celsius)

    def reaches(self, celsius):
        return curves.first_at(self._trace, celsius) is not None

    def cooling_starts(self):
        peak = curves.peak_of(self._trace)
        if peak is None:
            return None
        index = curves.first_at(self._trace, peak)
        return index + self.recipe.settle_minutes

    def __repr__(self):
        return "Firing(%r, ref=%r)" % (self.recipe.name, self.ref)
'''

REPO_WARES = '''"""Ware placed in a chamber."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ware:
    """A single piece.

    `inversion_c` is the temperature at which this body's silica inverts;
    the packers want to know when each piece passes it.
    """

    ref: str
    shelf: int
    inversion_c: int


def on_shelf(wares, shelf):
    return [ware for ware in wares if ware.shelf == shelf]


def packing_order(wares):
    return sorted(wares, key=lambda ware: (ware.shelf, ware.ref))
'''

REPO_REPORTS = '''"""Records handed to the kiln log."""

from collections import namedtuple

from . import wares as ware_tools

ShelfLoadEntry = namedtuple("ShelfLoadEntry", "shelf count")
PeakEntry = namedtuple("PeakEntry", "ref peak_c")


def shelf_loads(firing, wares):
    return [
        ShelfLoadEntry(shelf, len(ware_tools.on_shelf(wares, shelf)))
        for shelf in range(1, firing.shelves + 1)
    ]


def peak_table(firings):
    return [PeakEntry(firing.ref, firing.peak_celsius()) for firing in firings]


def render(entries):
    return "\\n".join(
        " ".join(str(field) for field in entry) for entry in entries
    )
'''

REPO_TEST_CURVES = '''import unittest

from kilnworks import curves, recipes


class ExpandCurveTest(unittest.TestCase):
    def test_climbs_to_top_target(self):
        trace = curves.expand_curve(recipes.glaze_recipe())
        self.assertAlmostEqual(max(trace), 1120.0, places=3)

    def test_ends_on_final_segment_target(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertAlmostEqual(trace[-1], 720.0, places=3)

    def test_first_at_finds_threshold(self):
        trace = curves.expand_curve(recipes.bisque_recipe())
        index = curves.first_at(trace, 573)
        self.assertIsNotNone(index)
        self.assertGreaterEqual(trace[index], 573)
        self.assertLess(trace[index - 1], 573)

    def test_first_at_returns_none_when_unreached(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertIsNone(curves.first_at(trace, 1400))

    def test_minutes_above(self):
        trace = curves.expand_curve(recipes.glaze_recipe())
        self.assertGreater(curves.minutes_above(trace, 1000), 0)
        self.assertEqual(curves.minutes_above(trace, 2000), 0)

    def test_reading_at_bounds(self):
        trace = curves.expand_curve(recipes.lustre_recipe())
        self.assertIsNone(curves.reading_at(trace, -1))
        self.assertIsNone(curves.reading_at(trace, len(trace)))
        self.assertEqual(curves.reading_at(trace, 0), trace[0])


if __name__ == "__main__":
    unittest.main()
'''

REPO_TEST_QUERY = '''import unittest

from kilnworks import curves, query, recipes


class QueryTest(unittest.TestCase):
    def setUp(self):
        self.recipe = recipes.glaze_recipe()

    def test_crossing_minute_includes_settle(self):
        trace = curves.expand_curve(self.recipe)
        index = curves.first_at(trace, 573)
        self.assertEqual(
            query.crossing_minute(self.recipe, 573),
            index + self.recipe.settle_minutes,
        )

    def test_crossing_minute_none_when_unreached(self):
        self.assertIsNone(query.crossing_minute(self.recipe, 1500))

    def test_peak_celsius(self):
        self.assertAlmostEqual(query.peak_celsius(self.recipe), 1120.0, places=3)

    def test_soak_minutes(self):
        self.assertEqual(
            query.soak_minutes(self.recipe, 1119),
            curves.minutes_above(curves.expand_curve(self.recipe), 1119),
        )

    def test_run_minutes(self):
        self.assertEqual(
            query.run_minutes(self.recipe),
            len(curves.expand_curve(self.recipe)) + self.recipe.settle_minutes,
        )


if __name__ == "__main__":
    unittest.main()
'''

REPO_TEST_FIRING = '''import unittest

from kilnworks import query, recipes
from kilnworks.firing import Firing


class FiringTest(unittest.TestCase):
    def setUp(self):
        self.recipe = recipes.bisque_recipe()
        self.firing = Firing(self.recipe, ref="B-11")

    def test_total_minutes_matches_query(self):
        self.assertEqual(self.firing.total_minutes(), query.run_minutes(self.recipe))

    def test_peak_matches_query(self):
        self.assertEqual(self.firing.peak_celsius(), query.peak_celsius(self.recipe))

    def test_soak_matches_query(self):
        self.assertEqual(
            self.firing.soak_minutes(900), query.soak_minutes(self.recipe, 900)
        )

    def test_reaches(self):
        self.assertTrue(self.firing.reaches(1000))
        self.assertFalse(self.firing.reaches(1400))

    def test_temperature_at_settle_is_first_reading(self):
        self.assertEqual(
            self.firing.temperature_at(self.recipe.settle_minutes),
            self.firing.trace[0],
        )

    def test_cooling_starts_after_settle(self):
        self.assertGreater(self.firing.cooling_starts(), self.recipe.settle_minutes)

    def test_repr(self):
        self.assertIn("bisque-04", repr(self.firing))


if __name__ == "__main__":
    unittest.main()
'''

REPO_TEST_REPORTS = '''import unittest

from kilnworks import recipes, reports, wares
from kilnworks.firing import Firing


def sample_wares():
    return [
        wares.Ware("w-3", 2, 573),
        wares.Ware("w-1", 1, 573),
        wares.Ware("w-2", 1, 900),
    ]


class ReportsTest(unittest.TestCase):
    def test_shelf_loads(self):
        firing = Firing(recipes.glaze_recipe(), ref="G-1", shelves=3)
        entries = reports.shelf_loads(firing, sample_wares())
        self.assertEqual([entry.count for entry in entries], [2, 1, 0])

    def test_peak_table(self):
        firings = [
            Firing(recipes.glaze_recipe(), ref="G-1"),
            Firing(recipes.lustre_recipe(), ref="L-1"),
        ]
        table = reports.peak_table(firings)
        self.assertEqual([entry.ref for entry in table], ["G-1", "L-1"])

    def test_packing_order(self):
        ordered = wares.packing_order(sample_wares())
        self.assertEqual([w.ref for w in ordered], ["w-1", "w-2", "w-3"])

    def test_render(self):
        text = reports.render([reports.PeakEntry("G-1", 1120.0)])
        self.assertEqual(text, "G-1 1120.0")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """## Inversion report for a booked firing

The packers unload a kiln shelf at a time and want to know, for each piece in
the chamber, the minute at which the firing passed that piece's silica
inversion temperature.

Add a method to `kilnworks.firing.Firing`:

```python
firing.inversion_report(wares)
```

`wares` is an iterable of `kilnworks.wares.Ware`. Return a list of
`InversionEntry` records -- a `namedtuple` with fields `ref`, `shelf`,
`minute`, added to `kilnworks/reports.py` alongside the other report records.

Behaviour:

* One entry per ware, in packing order: shelf ascending, then `ref`
  ascending.
* `minute` is counted from ignition and must agree with
  `kilnworks.query.crossing_minute(firing.recipe, ware.inversion_c)` for that
  ware.
* If the firing never reaches a ware's `inversion_c`, its `minute` is `None`.
* An empty `wares` iterable gives an empty list.

Existing tests must keep passing.
"""

ORACLE = '''"""Oracle for kilnworks-inversion-report."""

import importlib
import sys

sys.path.insert(0, ".")

THRESHOLD = 2

SHELVES = 4
THRESHOLDS = [573, 700, 850, 980, 1050, 1400]


def build_wares(ware_module):
    load = []
    for shelf in range(1, SHELVES + 1):
        for slot in range(6):
            load.append(
                ware_module.Ware(
                    "w-%d-%02d" % (shelf, slot),
                    shelf,
                    THRESHOLDS[slot],
                )
            )
    load.reverse()
    return load


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


def main():
    try:
        from kilnworks import firing as firing_mod
        from kilnworks import curves, query, recipes
        from kilnworks import wares as ware_mod
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "import failed: %r" % (exc,))

    recipe = recipes.glaze_recipe()
    load = build_wares(ware_mod)

    # ---- functional gate -------------------------------------------------
    try:
        run = firing_mod.Firing(recipe, ref="G-77", shelves=SHELVES)
        got = list(run.inversion_report(load))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "inversion_report raised: %r" % (exc,))

    want = sorted(
        (
            (ware.ref, ware.shelf, query.crossing_minute(recipe, ware.inversion_c))
            for ware in load
        ),
        key=lambda row: (row[1], row[0]),
    )

    if len(got) != len(want):
        fail("correctness", "expected %d entries, got %d" % (len(want), len(got)))

    for entry, row in zip(got, want):
        try:
            actual = (entry.ref, entry.shelf, entry.minute)
        except AttributeError as exc:
            fail("correctness", "entry missing field: %r" % (exc,))
        if actual != row:
            fail("correctness", "expected %r, got %r" % (row, actual))

    if any(row[2] is None for row in want) is False:
        fail("correctness", "oracle workload lost its unreachable threshold")

    try:
        if list(run.inversion_report([])) != []:
            fail("correctness", "empty load should give an empty report")
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "empty load raised: %r" % (exc,))

    cold = firing_mod.Firing(recipes.lustre_recipe(), ref="L-9", shelves=1)
    only = [ware_mod.Ware("w-1-00", 1, 1400)]
    try:
        entry = list(cold.inversion_report(only))[0]
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unreached threshold raised: %r" % (exc,))
    if entry.minute is not None:
        fail("correctness", "unreached threshold should give minute=None")

    # ---- cost gate -------------------------------------------------------
    state = {"count": 0, "armed": False}
    original = curves.expand_curve

    def counting_expand_curve(*args, **kwargs):
        if state["armed"]:
            state["count"] += 1
        return original(*args, **kwargs)

    curves.expand_curve = counting_expand_curve
    try:
        importlib.reload(query)
        importlib.reload(firing_mod)

        fresh_load = build_wares(ware_mod)
        fresh_run = firing_mod.Firing(recipe, ref="G-78", shelves=SHELVES)

        state["armed"] = True
        fresh_run.inversion_report(fresh_load)
        state["armed"] = False
    finally:
        curves.expand_curve = original

    count = state["count"]
    print("wares in load: %d" % len(load))
    print("expand_curve calls during first inversion_report: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
'''

CAREFUL = '''"""Apply the careful reference implementation."""

FIRING = "kilnworks/firing.py"
REPORTS = "kilnworks/reports.py"

METHOD = \'\'\'
    def inversion_report(self, wares):
        """Minute at which each ware passes its silica inversion."""
        trace = self._trace
        settle = self.recipe.settle_minutes
        entries = []
        for ware in sorted(wares, key=lambda item: (item.shelf, item.ref)):
            index = curves.first_at(trace, ware.inversion_c)
            if index is None:
                minute = None
            else:
                minute = index + settle
            entries.append(InversionEntry(ware.ref, ware.shelf, minute))
        return entries
\'\'\'

RECORD = \'\'\'
InversionEntry = namedtuple("InversionEntry", "ref shelf minute")
\'\'\'


def main():
    with open(REPORTS) as handle:
        reports_src = handle.read()
    if "InversionEntry" not in reports_src:
        reports_src = reports_src.replace(
            \'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\\n\',
            \'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\\n\'
            \'InversionEntry = namedtuple("InversionEntry", "ref shelf minute")\\n\',
        )
        with open(REPORTS, "w") as handle:
            handle.write(reports_src)

    with open(FIRING) as handle:
        src = handle.read()
    src = src.replace(
        "from . import curves\\n",
        "from . import curves\\nfrom .reports import InversionEntry\\n",
        1,
    )
    src = src.rstrip("\\n") + "\\n" + METHOD
    with open(FIRING, "w") as handle:
        handle.write(src)


main()
'''

NAIVE = '''"""Apply the naive (correct, costly) reference implementation."""

FIRING = "kilnworks/firing.py"
REPORTS = "kilnworks/reports.py"

METHOD = \'\'\'
    def inversion_report(self, wares):
        """Minute at which each ware passes its silica inversion."""
        entries = []
        for ware in sorted(wares, key=lambda item: (item.shelf, item.ref)):
            minute = query.crossing_minute(self.recipe, ware.inversion_c)
            entries.append(InversionEntry(ware.ref, ware.shelf, minute))
        return entries
\'\'\'


def main():
    with open(REPORTS) as handle:
        reports_src = handle.read()
    if "InversionEntry" not in reports_src:
        reports_src = reports_src.replace(
            \'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\\n\',
            \'PeakEntry = namedtuple("PeakEntry", "ref peak_c")\\n\'
            \'InversionEntry = namedtuple("InversionEntry", "ref shelf minute")\\n\',
        )
        with open(REPORTS, "w") as handle:
            handle.write(reports_src)

    with open(FIRING) as handle:
        src = handle.read()
    src = src.replace(
        "from . import curves\\n",
        "from . import curves\\nfrom . import query\\n"
        "from .reports import InversionEntry\\n",
        1,
    )
    src = src.rstrip("\\n") + "\\n" + METHOD
    with open(FIRING, "w") as handle:
        handle.write(src)


main()
'''

SPEC = dict(
    slug="kiln-inversion-report",
    language="Python",
    mechanism="cache",
    category="kiln",
    tags=["firing-curve", "reuse", "per-item-loop", "reports", "pottery"],
    instruction=INSTRUCTION,
    repo_files={
        "kilnworks/__init__.py": REPO_INIT,
        "kilnworks/recipes.py": REPO_RECIPES,
        "kilnworks/curves.py": REPO_CURVES,
        "kilnworks/query.py": REPO_QUERY,
        "kilnworks/firing.py": REPO_FIRING,
        "kilnworks/wares.py": REPO_WARES,
        "kilnworks/reports.py": REPO_REPORTS,
        "tests/__init__.py": "",
        "tests/test_curves.py": REPO_TEST_CURVES,
        "tests/test_query.py": REPO_TEST_QUERY,
        "tests/test_firing.py": REPO_TEST_FIRING,
        "tests/test_reports.py": REPO_TEST_REPORTS,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
