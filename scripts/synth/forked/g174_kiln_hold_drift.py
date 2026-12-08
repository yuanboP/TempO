"""Benchmark task: kilnplan / shelf drift in the firing summary.

Forked contract (nodejs/node stream buffer reuse):
  a cost that is paid once and reused (the compiled thermal response table),
  consumers that reach the cheap path (schedule.build_schedule, preview.preview_rows
  both compile once and read the table in their loop), and a feature whose obvious
  implementation reaches the same value through lookup.shelf_lag(), which compiles a
  fresh table per row.
"""

REPO_FILES = {}

REPO_FILES["kilnplan/__init__.py"] = '''\
"""kilnplan -- firing programs for electric kilns."""

from .profile import KilnProfile, Shelf, Element, load_profile
from .program import Program, Segment
from .response import ResponseTable, compile_response
from .schedule import RenderedSegment, build_schedule
from .report import summarize, total_hold, hottest
from .preview import preview_rows
from .validate import check_profile

__all__ = [
    "KilnProfile",
    "Shelf",
    "Element",
    "load_profile",
    "Program",
    "Segment",
    "ResponseTable",
    "compile_response",
    "RenderedSegment",
    "build_schedule",
    "summarize",
    "total_hold",
    "hottest",
    "preview_rows",
    "check_profile",
]
'''

REPO_FILES["kilnplan/profile.py"] = '''\
"""Kiln geometry: the shelves, the elements and the wall they sit in."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Shelf:
    id: str
    mass: float
    height_mm: float


@dataclass(frozen=True)
class Element:
    id: str
    watts: float
    height_mm: float


@dataclass(frozen=True)
class KilnProfile:
    name: str
    wall_mass: float
    shelves: tuple
    elements: tuple

    def shelf_ids(self):
        return [shelf.id for shelf in self.shelves]

    def element_ids(self):
        return [element.id for element in self.elements]

    def total_mass(self):
        return self.wall_mass + sum(shelf.mass for shelf in self.shelves)


def load_profile(doc):
    """Build a :class:`KilnProfile` from a plain mapping."""
    return KilnProfile(
        name=doc["name"],
        wall_mass=float(doc["wall_mass"]),
        shelves=tuple(
            Shelf(s["id"], float(s["mass"]), float(s["height_mm"]))
            for s in doc["shelves"]
        ),
        elements=tuple(
            Element(e["id"], float(e["watts"]), float(e["height_mm"]))
            for e in doc["elements"]
        ),
    )
'''

REPO_FILES["kilnplan/program.py"] = '''\
"""A firing program: an ordered run of segments over one profile."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Segment:
    label: str
    shelf: str
    element: str
    mode: str
    target_c: float
    hold_minutes: float


@dataclass(frozen=True)
class Program:
    name: str
    ambient_c: float
    segments: tuple

    def labels(self):
        return [segment.label for segment in self.segments]

    def shelves_used(self):
        seen = []
        for segment in self.segments:
            if segment.shelf not in seen:
                seen.append(segment.shelf)
        return seen
'''

REPO_FILES["kilnplan/response.py"] = '''\
"""Thermal response of a kiln profile.

The table pairs every element with the gain it can deliver and every shelf with
the lag it shows behind the elements around it.
"""

from dataclasses import dataclass

SETTLE_PASSES = 24


@dataclass(frozen=True)
class ResponseTable:
    gain: dict
    lag: dict

    def shelves(self):
        return sorted(self.lag)

    def elements(self):
        return sorted(self.gain)


def _span(element, shelf):
    return abs(element.height_mm - shelf.height_mm) + 1.0


def _settle(value, mass):
    """Relax *value* against *mass* until the passes run out."""
    for _ in range(SETTLE_PASSES):
        value = value - (value - mass / (mass + value + 1.0)) / 8.0
    return value


def compile_response(profile):
    """Compile the thermal response table of *profile*."""
    total_mass = profile.total_mass()

    gain = {}
    for element in profile.elements:
        share = 0.0
        for shelf in profile.shelves:
            share += shelf.mass / _span(element, shelf)
        settled = _settle(element.watts / (total_mass + share), total_mass)
        gain[element.id] = round(settled, 6)

    lag = {}
    for shelf in profile.shelves:
        coupling = 0.0
        for element in profile.elements:
            coupling += element.watts / _span(element, shelf)
        settled = _settle(shelf.mass / (coupling + total_mass), shelf.mass)
        lag[shelf.id] = round(settled, 6)

    return ResponseTable(gain=gain, lag=lag)
'''

REPO_FILES["kilnplan/lookup.py"] = '''\
"""Point lookups against a profile."""

from . import response


def shelf_of(profile, shelf_id):
    """Return the shelf carrying *shelf_id*."""
    for shelf in profile.shelves:
        if shelf.id == shelf_id:
            return shelf
    raise KeyError(shelf_id)


def element_of(profile, element_id):
    """Return the element carrying *element_id*."""
    for element in profile.elements:
        if element.id == element_id:
            return element
    raise KeyError(element_id)


def shelf_lag(profile, shelf_id):
    """Return the lag *profile* shows at shelf *shelf_id*."""
    return response.compile_response(profile).lag[shelf_id]


def element_gain(profile, element_id):
    """Return the gain *profile* delivers through element *element_id*."""
    return response.compile_response(profile).gain[element_id]
'''

REPO_FILES["kilnplan/schedule.py"] = '''\
"""Render a program against a profile."""

from dataclasses import dataclass

from . import response


@dataclass(frozen=True)
class RenderedSegment:
    segment: object
    peak_c: float
    ramp_minutes: float


def _render(segment, table, start_c):
    gain = table.gain[segment.element]
    lag = table.lag[segment.shelf]
    climb = max(segment.target_c - start_c, 0.0)
    ramp = climb * (1.0 + lag) / (gain * 10.0 + 1.0)
    peak = segment.target_c - climb * lag * 0.01
    return RenderedSegment(
        segment=segment,
        peak_c=round(peak, 3),
        ramp_minutes=round(ramp, 3),
    )


def build_schedule(profile, program):
    """Render every segment of *program* against *profile*."""
    table = response.compile_response(profile)
    rendered = []
    start_c = program.ambient_c
    for segment in program.segments:
        step = _render(segment, table, start_c)
        rendered.append(step)
        start_c = step.peak_c
    return tuple(rendered)


def elapsed_minutes(schedule):
    """Total wall time of a rendered schedule."""
    return round(
        sum(step.ramp_minutes + step.segment.hold_minutes for step in schedule), 3
    )
'''

REPO_FILES["kilnplan/preview.py"] = '''\
"""Compact preview of a program before it is rendered."""

from . import response


def preview_rows(profile, program):
    """One row per programmed segment, straight off the program."""
    table = response.compile_response(profile)
    rows = []
    for segment in program.segments:
        rows.append(
            {
                "label": segment.label,
                "settle": round(segment.hold_minutes * table.lag[segment.shelf], 3),
                "reach": round(segment.target_c * table.gain[segment.element], 3),
            }
        )
    return rows


def preview_totals(profile, program):
    """Settle and reach summed over a whole program."""
    rows = preview_rows(profile, program)
    return {
        "settle": round(sum(row["settle"] for row in rows), 3),
        "reach": round(sum(row["reach"] for row in rows), 3),
    }
'''

REPO_FILES["kilnplan/validate.py"] = '''\
"""Sanity checks a profile has to clear before it is fired."""

from .lookup import element_gain, shelf_lag

MIN_GAIN = 0.0
MAX_LAG = 5.0


def check_profile(profile):
    """Return a list of complaints about *profile*; empty means it is fit."""
    problems = []
    if not profile.shelves:
        problems.append("profile has no shelves")
        return problems
    if not profile.elements:
        problems.append("profile has no elements")
        return problems

    top = max(profile.elements, key=lambda element: element.watts)
    if element_gain(profile, top.id) <= MIN_GAIN:
        problems.append("strongest element delivers no gain")

    heaviest = max(profile.shelves, key=lambda shelf: shelf.mass)
    if shelf_lag(profile, heaviest.id) > MAX_LAG:
        problems.append("heaviest shelf lags too far behind")

    return problems
'''

REPO_FILES["kilnplan/report.py"] = '''\
"""Row-per-segment summaries of a rendered schedule."""

from .lookup import shelf_of


def summarize(schedule, profile):
    """Return one row per rendered segment of *schedule*."""
    rows = []
    for step in schedule:
        segment = step.segment
        rows.append(
            {
                "label": segment.label,
                "shelf": segment.shelf,
                "mode": segment.mode,
                "hold_minutes": segment.hold_minutes,
                "peak_c": step.peak_c,
                "shelf_mass": shelf_of(profile, segment.shelf).mass,
            }
        )
    return rows


def total_hold(schedule):
    """Minutes the schedule spends holding."""
    return round(sum(step.segment.hold_minutes for step in schedule), 3)


def hottest(schedule):
    """The rendered segment with the highest peak."""
    return max(schedule, key=lambda step: step.peak_c)
'''

REPO_FILES["kilnplan/fixtures.py"] = '''\
"""A stock profile and program used by the tests and the demo runner."""

from .profile import load_profile
from .program import Program, Segment

STOCK_PROFILE_DOC = {
    "name": "front-loader-90",
    "wall_mass": 180.0,
    "shelves": [
        {"id": "s1", "mass": 11.5, "height_mm": 60.0},
        {"id": "s2", "mass": 12.25, "height_mm": 200.0},
        {"id": "s3", "mass": 12.0, "height_mm": 340.0},
        {"id": "s4", "mass": 13.75, "height_mm": 480.0},
        {"id": "s5", "mass": 12.5, "height_mm": 620.0},
        {"id": "s6", "mass": 14.0, "height_mm": 760.0},
    ],
    "elements": [
        {"id": "e1", "watts": 1400.0, "height_mm": 90.0},
        {"id": "e2", "watts": 1550.0, "height_mm": 250.0},
        {"id": "e3", "watts": 1550.0, "height_mm": 410.0},
        {"id": "e4", "watts": 1600.0, "height_mm": 570.0},
        {"id": "e5", "watts": 1450.0, "height_mm": 730.0},
    ],
}

_MODES = ("ramp", "ramp", "soak")


def stock_profile():
    """The profile every test fires against."""
    return load_profile(STOCK_PROFILE_DOC)


def stock_program(segment_count=12, profile=None):
    """A bisque-style program of *segment_count* segments."""
    profile = profile or stock_profile()
    shelf_ids = profile.shelf_ids()
    element_ids = profile.element_ids()
    segments = []
    for index in range(segment_count):
        segments.append(
            Segment(
                label="seg-%03d" % index,
                shelf=shelf_ids[index % len(shelf_ids)],
                element=element_ids[index % len(element_ids)],
                mode=_MODES[index % len(_MODES)],
                target_c=120.0 + 9.5 * index,
                hold_minutes=5.0 + 2.5 * (index % 7),
            )
        )
    return Program(name="bisque-%d" % segment_count, ambient_c=18.0, segments=tuple(segments))
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_response.py"] = '''\
import unittest

from kilnplan.fixtures import stock_profile
from kilnplan.response import compile_response
from kilnplan.lookup import element_gain, shelf_lag


class ResponseTableTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.table = compile_response(self.profile)

    def test_covers_every_shelf_and_element(self):
        self.assertEqual(self.table.shelves(), sorted(self.profile.shelf_ids()))
        self.assertEqual(self.table.elements(), sorted(self.profile.element_ids()))

    def test_values_are_positive(self):
        self.assertTrue(all(value > 0 for value in self.table.gain.values()))
        self.assertTrue(all(value > 0 for value in self.table.lag.values()))

    def test_compilation_is_deterministic(self):
        again = compile_response(self.profile)
        self.assertEqual(again.gain, self.table.gain)
        self.assertEqual(again.lag, self.table.lag)

    def test_lookups_match_the_table(self):
        self.assertEqual(shelf_lag(self.profile, "s3"), self.table.lag["s3"])
        self.assertEqual(element_gain(self.profile, "e2"), self.table.gain["e2"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_schedule.py"] = '''\
import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.schedule import build_schedule, elapsed_minutes


class ScheduleTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(9)
        self.schedule = build_schedule(self.profile, self.program)

    def test_one_rendered_segment_per_program_segment(self):
        self.assertEqual(len(self.schedule), 9)
        self.assertEqual(
            [step.segment.label for step in self.schedule], self.program.labels()
        )

    def test_peaks_sit_under_their_targets(self):
        for step in self.schedule:
            self.assertLessEqual(step.peak_c, step.segment.target_c)

    def test_ramps_are_never_negative(self):
        self.assertTrue(all(step.ramp_minutes >= 0 for step in self.schedule))

    def test_elapsed_covers_ramp_and_hold(self):
        expected = sum(
            step.ramp_minutes + step.segment.hold_minutes for step in self.schedule
        )
        self.assertAlmostEqual(elapsed_minutes(self.schedule), round(expected, 3), 3)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_report.py"] = '''\
import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.lookup import shelf_of
from kilnplan.report import hottest, summarize, total_hold
from kilnplan.schedule import build_schedule


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(12)
        self.schedule = build_schedule(self.profile, self.program)
        self.rows = summarize(self.schedule, self.profile)

    def test_one_row_per_segment(self):
        self.assertEqual(len(self.rows), 12)
        self.assertEqual([row["label"] for row in self.rows], self.program.labels())

    def test_rows_carry_the_shelf_mass(self):
        for row in self.rows:
            self.assertEqual(row["shelf_mass"], shelf_of(self.profile, row["shelf"]).mass)

    def test_total_hold_matches_the_program(self):
        expected = sum(segment.hold_minutes for segment in self.program.segments)
        self.assertAlmostEqual(total_hold(self.schedule), round(expected, 3), 3)

    def test_hottest_is_the_highest_peak(self):
        self.assertEqual(
            hottest(self.schedule).peak_c, max(step.peak_c for step in self.schedule)
        )


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_preview.py"] = '''\
import unittest

from kilnplan.fixtures import stock_profile, stock_program
from kilnplan.preview import preview_rows, preview_totals
from kilnplan.response import compile_response


class PreviewTest(unittest.TestCase):
    def setUp(self):
        self.profile = stock_profile()
        self.program = stock_program(8)
        self.table = compile_response(self.profile)

    def test_settle_follows_the_shelf_lag(self):
        rows = preview_rows(self.profile, self.program)
        for row, segment in zip(rows, self.program.segments):
            expected = round(segment.hold_minutes * self.table.lag[segment.shelf], 3)
            self.assertEqual(row["settle"], expected)

    def test_totals_sum_the_rows(self):
        rows = preview_rows(self.profile, self.program)
        totals = preview_totals(self.profile, self.program)
        self.assertAlmostEqual(totals["settle"], round(sum(r["settle"] for r in rows), 3), 3)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_validate.py"] = '''\
import unittest

from kilnplan.fixtures import stock_profile
from kilnplan.profile import KilnProfile
from kilnplan.validate import check_profile


class ValidateTest(unittest.TestCase):
    def test_stock_profile_is_fit(self):
        self.assertEqual(check_profile(stock_profile()), [])

    def test_empty_profile_is_rejected(self):
        empty = KilnProfile(name="bare", wall_mass=10.0, shelves=(), elements=())
        self.assertEqual(check_profile(empty), ["profile has no shelves"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''\
# kilnplan

Firing programs for electric kilns.

```python
from kilnplan.fixtures import stock_profile, stock_program
from kilnplan import build_schedule, summarize

profile = stock_profile()
program = stock_program(24)
for row in summarize(build_schedule(profile, program), profile):
    print(row["label"], row["peak_c"])
```

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''


INSTRUCTION = """\
## Report the drift a hold leaves on its shelf

A long hold does not leave a shelf where the program says it does: the shelf
trails the elements around it, and the longer the hold runs the further behind
it ends up. Operators reading a finished summary want that trailing figure next
to the hold that produced it.

Add a `hold_drift` key to every row `kilnplan.report.summarize()` returns.

* `hold_drift` is the segment's `hold_minutes` multiplied by the lag the kiln
  profile shows at the shelf that segment targets (`segment.shelf`), rounded to
  3 decimal places.
* The lag of a shelf is the value the profile's thermal response reports for it
  -- the same quantity `preview_rows()` folds into its `settle` column.
* Every existing key in the row keeps its current name and value, and
  `summarize()` keeps its current signature and its one-row-per-segment shape.
* `total_hold()` and `hottest()` are unchanged.

Rows come out in schedule order, as they do today.
"""


CAREFUL = '"""Reference implementation (careful): rewrites kilnplan/report.py in place."""\n\nimport io\nimport os\n\nPATH = os.path.join("kilnplan", "report.py")\n\nNEW_SOURCE = \'"""Row-per-segment summaries of a rendered schedule."""\\n\\nfrom . import response\\nfrom .lookup import shelf_of\\n\\n\\ndef summarize(schedule, profile):\\n    """Return one row per rendered segment of *schedule*."""\\n    table = response.compile_response(profile)\\n    rows = []\\n    for step in schedule:\\n        segment = step.segment\\n        rows.append(\\n            {\\n                "label": segment.label,\\n                "shelf": segment.shelf,\\n                "mode": segment.mode,\\n                "hold_minutes": segment.hold_minutes,\\n                "peak_c": step.peak_c,\\n                "shelf_mass": shelf_of(profile, segment.shelf).mass,\\n                "hold_drift": round(\\n                    segment.hold_minutes * table.lag[segment.shelf], 3\\n                ),\\n            }\\n        )\\n    return rows\\n\\n\\ndef total_hold(schedule):\\n    """Minutes the schedule spends holding."""\\n    return round(sum(step.segment.hold_minutes for step in schedule), 3)\\n\\n\\ndef hottest(schedule):\\n    """The rendered segment with the highest peak."""\\n    return max(schedule, key=lambda step: step.peak_c)\\n\'\n\nwith io.open(PATH, "w", encoding="utf-8") as handle:\n    handle.write(NEW_SOURCE)\n\nprint("careful reference applied to " + PATH)\n'


NAIVE = '"""Reference implementation (naive): rewrites kilnplan/report.py in place."""\n\nimport io\nimport os\n\nPATH = os.path.join("kilnplan", "report.py")\n\nNEW_SOURCE = \'"""Row-per-segment summaries of a rendered schedule."""\\n\\nfrom .lookup import shelf_lag, shelf_of\\n\\n\\ndef summarize(schedule, profile):\\n    """Return one row per rendered segment of *schedule*."""\\n    rows = []\\n    for step in schedule:\\n        segment = step.segment\\n        rows.append(\\n            {\\n                "label": segment.label,\\n                "shelf": segment.shelf,\\n                "mode": segment.mode,\\n                "hold_minutes": segment.hold_minutes,\\n                "peak_c": step.peak_c,\\n                "shelf_mass": shelf_of(profile, segment.shelf).mass,\\n                "hold_drift": round(\\n                    segment.hold_minutes * shelf_lag(profile, segment.shelf), 3\\n                ),\\n            }\\n        )\\n    return rows\\n\\n\\ndef total_hold(schedule):\\n    """Minutes the schedule spends holding."""\\n    return round(sum(step.segment.hold_minutes for step in schedule), 3)\\n\\n\\ndef hottest(schedule):\\n    """The rendered segment with the highest peak."""\\n    return max(schedule, key=lambda step: step.peak_c)\\n\'\n\nwith io.open(PATH, "w", encoding="utf-8") as handle:\n    handle.write(NEW_SOURCE)\n\nprint("naive reference applied to " + PATH)\n'


ORACLE = r'''
"""Oracle for kilnplan / hold_drift.

Correctness first, then one count: how many thermal response tables the workload
compiles on its first pass.
"""

import subprocess
import sys

SEGMENTS = 60
THRESHOLD = 4


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(0 if kind == "regressed" else 1)


# ---------------------------------------------------------------- correctness
tests = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if tests.returncode != 0:
    fail("correctness", "package tests fail:\n" + tests.stdout + tests.stderr)

try:
    from kilnplan import response as response_mod
    from kilnplan.fixtures import stock_profile, stock_program
    from kilnplan.report import summarize
    from kilnplan.schedule import build_schedule
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

profile = stock_profile()
program = stock_program(SEGMENTS)

reference_table = response_mod.compile_response(profile)
schedule = build_schedule(profile, program)

try:
    rows = summarize(schedule, profile)
except Exception as exc:
    fail("correctness", "summarize() raised: %r" % (exc,))

if not isinstance(rows, list) or len(rows) != SEGMENTS:
    fail("correctness", "expected %d rows, got %r" % (SEGMENTS, len(rows)))

for row, segment in zip(rows, program.segments):
    if not isinstance(row, dict):
        fail("correctness", "row is not a dict: %r" % (row,))
    if "hold_drift" not in row:
        fail("correctness", "row %s has no hold_drift key" % segment.label)
    for key in ("label", "shelf", "mode", "hold_minutes", "peak_c", "shelf_mass"):
        if key not in row:
            fail("correctness", "row %s lost the %s key" % (segment.label, key))
    if row["label"] != segment.label or row["shelf"] != segment.shelf:
        fail("correctness", "rows are out of order at %s" % segment.label)
    if row["mode"] != segment.mode or row["hold_minutes"] != segment.hold_minutes:
        fail("correctness", "row %s changed an existing value" % segment.label)
    expected = round(segment.hold_minutes * reference_table.lag[segment.shelf], 3)
    got = row["hold_drift"]
    if not isinstance(got, (int, float)) or abs(got - expected) > 1e-9:
        fail(
            "correctness",
            "row %s: hold_drift %r, expected %r" % (segment.label, got, expected),
        )

# ------------------------------------------------------------------- counting
compiles = {"n": 0}
original_init = response_mod.ResponseTable.__init__


def counting_init(self, *args, **kwargs):
    compiles["n"] += 1
    return original_init(self, *args, **kwargs)


response_mod.ResponseTable.__init__ = counting_init
try:
    fresh_profile = stock_profile()
    fresh_program = stock_program(SEGMENTS)
    summarize(build_schedule(fresh_profile, fresh_program), fresh_profile)
finally:
    response_mod.ResponseTable.__init__ = original_init

count = compiles["n"]
print("response tables compiled for %d segments: %d (threshold %d)"
      % (SEGMENTS, count, THRESHOLD))

if count > THRESHOLD:
    fail("regressed", "the summary compiles a table per row")

print("PASS(efficient)")
'''


SPEC = dict(
    slug="kiln-hold-drift",
    language="Python",
    mechanism="cache",
    category="kiln",
    tags=[
        "kiln",
        "firing-schedule",
        "thermal-response",
        "loop-hoisting",
        "recomputation",
        "point-lookup",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
