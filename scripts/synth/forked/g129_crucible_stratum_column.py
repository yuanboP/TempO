"""Benchmark task: crucible / stratum-column.

Forked contract: a grouping object factorises its key table once and hands the
codes to every consumer; a new feature that re-derives the grouping per row
loses the shared table.
"""

# ---------------------------------------------------------------- repo files

INIT_PY = '''\
"""crucible -- batch stratification for a metallurgical assay bench."""

from .models import Specimen, Batch
from .rules import StratumSpec, AXES
from .stratify import GroupedBatch, factorise

__all__ = [
    "Specimen",
    "Batch",
    "StratumSpec",
    "AXES",
    "GroupedBatch",
    "factorise",
]
'''

MODELS_PY = '''\
"""Bench objects: a specimen drawn from a melt, and the docket it arrived on."""

from dataclasses import dataclass

from .stratify import GroupedBatch


@dataclass(frozen=True)
class Specimen:
    tag: str
    alloy: str
    furnace: str
    mass_g: float
    drawn_shift: int


class Batch:
    """An ordered docket of specimens booked in together."""

    def __init__(self, docket, specimens):
        self.docket = docket
        self._specimens = tuple(specimens)

    def __len__(self):
        return len(self._specimens)

    def __iter__(self):
        return iter(self._specimens)

    def __getitem__(self, index):
        return self._specimens[index]

    def __repr__(self):
        return "Batch(docket=%r, n=%d)" % (self.docket, len(self._specimens))

    @property
    def specimens(self):
        return self._specimens

    def tags(self):
        return tuple(s.tag for s in self._specimens)

    def grouped(self, spec):
        """Group this batch along ``spec``."""
        return GroupedBatch(self, spec)
'''

RULES_PY = '''\
"""Axis rules that turn a specimen into the coordinates of a stratum."""

import bisect
from dataclasses import dataclass

ALLOY_FAMILIES = {
    "ni718": "nickel",
    "ni625": "nickel",
    "ni939": "nickel",
    "ti64": "titanium",
    "ti5553": "titanium",
    "al7075": "aluminium",
    "al2024": "aluminium",
    "ss316": "steel",
    "ss410": "steel",
    "cu101": "copper",
}

MASS_EDGES = (25.0, 120.0, 400.0)
MASS_BANDS = ("trace", "light", "standard", "heavy")

SHIFT_WINDOWS = {0: "night", 1: "day", 2: "day", 3: "swing"}


def alloy_family(code):
    return ALLOY_FAMILIES.get(str(code).strip().lower(), "unclassified")


def mass_band(mass_g):
    return MASS_BANDS[bisect.bisect_right(MASS_EDGES, float(mass_g))]

def shift_window(drawn_shift):
    return SHIFT_WINDOWS.get(drawn_shift, "unlogged")


AXES = {
    "family": lambda s: alloy_family(s.alloy),
    "band": lambda s: mass_band(s.mass_g),
    "window": lambda s: shift_window(s.drawn_shift),
    "furnace": lambda s: s.furnace.strip().upper(),
}


@dataclass(frozen=True)
class StratumSpec:
    """A tuple of axis names; together they name one stratum."""

    axes: tuple

    def __post_init__(self):
        if not self.axes:
            raise ValueError("a stratum spec needs at least one axis")
        unknown = [a for a in self.axes if a not in AXES]
        if unknown:
            raise KeyError("unknown axis: %s" % ", ".join(sorted(unknown)))

    def key_for(self, specimen):
        return tuple(AXES[axis](specimen) for axis in self.axes)

    def render(self, key):
        return " / ".join(key)
'''

STRATIFY_PY = '''\
"""Stratification: assign each specimen in a batch an integer stratum code."""


def factorise(batch, spec):
    """Return ``(codes, levels)`` for ``batch`` under ``spec``.

    ``codes[i]`` indexes ``levels``; levels appear in order of first sighting.
    """
    seen = {}
    levels = []
    codes = []
    for specimen in batch:
        key = spec.key_for(specimen)
        code = seen.get(key)
        if code is None:
            code = len(levels)
            seen[key] = code
            levels.append(key)
        codes.append(code)
    return tuple(codes), tuple(levels)


class GroupedBatch:
    """A batch viewed along a stratum spec."""

    def __init__(self, batch, spec):
        self.batch = batch
        self.spec = spec
        self._table = None

    def __repr__(self):
        return "GroupedBatch(%r, axes=%r)" % (self.batch, self.spec.axes)

    def _resolve(self):
        if self._table is None:
            self._table = factorise(self.batch, self.spec)
        return self._table

    @property
    def codes(self):
        return self._resolve()[0]

    @property
    def levels(self):
        return self._resolve()[1]

    def level_names(self):
        return tuple(self.spec.render(key) for key in self.levels)

    def label_at(self, index):
        return self.spec.render(self.levels[self.codes[index]])

    def partitions(self):
        buckets = {}
        for position, code in enumerate(self.codes):
            buckets.setdefault(code, []).append(position)
        names = self.level_names()
        return tuple(
            (names[code], tuple(members)) for code, members in sorted(buckets.items())
        )

    def members_of(self, label):
        for name, members in self.partitions():
            if name == label:
                return members
        raise KeyError(label)
'''

REPORT_PY = '''\
"""Bench reports drawn off a stratified batch."""


def stratum_tally(batch, spec):
    """(label, count) for every stratum present in ``batch``."""
    grouped = batch.grouped(spec)
    return tuple((name, len(members)) for name, members in grouped.partitions())


def mass_profile(batch, spec):
    """(label, mean mass in grams) for every stratum present in ``batch``."""
    grouped = batch.grouped(spec)
    rows = []
    for name, members in grouped.partitions():
        masses = [batch[position].mass_g for position in members]
        rows.append((name, round(sum(masses) / len(masses), 4)))
    return tuple(rows)


def heaviest_tags(batch, spec):
    """The tag of the heaviest specimen in each stratum."""
    grouped = batch.grouped(spec)
    picks = []
    for _name, members in grouped.partitions():
        pick = max(members, key=lambda position: batch[position].mass_g)
        picks.append((grouped.label_at(pick), batch[pick].tag))
    return tuple(picks)


def furnace_spread(batch, spec):
    """How many distinct furnaces contributed to each stratum."""
    grouped = batch.grouped(spec)
    rows = []
    for name, members in grouped.partitions():
        furnaces = {batch[position].furnace.strip().upper() for position in members}
        rows.append((name, len(furnaces)))
    return tuple(rows)


def thin_strata(batch, spec, floor=2):
    """Labels of strata holding fewer than ``floor`` specimens."""
    grouped = batch.grouped(spec)
    return tuple(
        name for name, members in grouped.partitions() if len(members) < floor
    )
'''

FIXTURES_PY = '''\
"""Deterministic dockets used by the tests and the bench demos."""

from .models import Batch, Specimen

_ALLOYS = ("ni718", "ti64", "al7075", "ss316", "ni625", "cu101", "zz000", "ti5553")
_FURNACES = ("f1", "f2", "f3", "f4", "f5")


def demo_batch(count, docket="D-0001"):
    specimens = []
    for i in range(count):
        specimens.append(
            Specimen(
                tag="S%05d" % i,
                alloy=_ALLOYS[(i * 5) % len(_ALLOYS)],
                furnace=_FURNACES[(i * 3) % len(_FURNACES)],
                mass_g=round(4.0 + ((i * 37) % 900) * 0.75, 3),
                drawn_shift=(i * 2) % 5,
            )
        )
    return Batch(docket, specimens)


def ragged_batch():
    """A short docket that exercises the fallback branches of every axis."""
    return Batch(
        "D-RAGGED",
        [
            Specimen("R001", "ni718", "f1", 10.0, 0),
            Specimen("R002", " NI718 ", "F1", 24.999, 0),
            Specimen("R003", "zz000", "f2", 120.0, 9),
            Specimen("R004", "ti64", "f2", 400.0, 3),
            Specimen("R005", "ti64", "f3", 400.001, 2),
        ],
    )
'''

TEST_STRATIFY_PY = '''\
import unittest

from crucible.fixtures import demo_batch, ragged_batch
from crucible.rules import StratumSpec, alloy_family, mass_band, shift_window
from crucible.stratify import factorise


class AxisRules(unittest.TestCase):
    def test_alloy_family_normalises(self):
        self.assertEqual(alloy_family(" NI718 "), "nickel")
        self.assertEqual(alloy_family("zz000"), "unclassified")

    def test_mass_bands_are_left_open(self):
        self.assertEqual(mass_band(24.999), "trace")
        self.assertEqual(mass_band(25.0), "light")
        self.assertEqual(mass_band(120.0), "standard")
        self.assertEqual(mass_band(399.999), "standard")
        self.assertEqual(mass_band(400.0), "heavy")

    def test_shift_windows(self):
        self.assertEqual(shift_window(0), "night")
        self.assertEqual(shift_window(2), "day")
        self.assertEqual(shift_window(9), "unlogged")


class Factorise(unittest.TestCase):
    def test_levels_in_first_sighting_order(self):
        spec = StratumSpec(("family",))
        codes, levels = factorise(ragged_batch(), spec)
        self.assertEqual(levels[0], ("nickel",))
        self.assertEqual(codes[0], 0)
        self.assertEqual(codes[1], 0)
        self.assertEqual(len(levels), len(set(levels)))

    def test_codes_index_levels(self):
        spec = StratumSpec(("family", "band"))
        batch = demo_batch(60)
        codes, levels = factorise(batch, spec)
        self.assertEqual(len(codes), len(batch))
        for position, code in enumerate(codes):
            self.assertEqual(levels[code], spec.key_for(batch[position]))

    def test_empty_batch(self):
        from crucible.models import Batch

        codes, levels = factorise(Batch("D-EMPTY", []), StratumSpec(("family",)))
        self.assertEqual(codes, ())
        self.assertEqual(levels, ())


class Grouping(unittest.TestCase):
    def test_partitions_cover_the_batch(self):
        batch = demo_batch(80)
        grouped = batch.grouped(StratumSpec(("family", "window")))
        covered = []
        for _name, members in grouped.partitions():
            covered.extend(members)
        self.assertEqual(sorted(covered), list(range(len(batch))))

    def test_label_at_matches_spec(self):
        batch = demo_batch(40)
        spec = StratumSpec(("furnace", "band"))
        grouped = batch.grouped(spec)
        for position in range(len(batch)):
            self.assertEqual(
                grouped.label_at(position), spec.render(spec.key_for(batch[position]))
            )

    def test_members_of_round_trips(self):
        batch = demo_batch(30)
        grouped = batch.grouped(StratumSpec(("family",)))
        name, members = grouped.partitions()[0]
        self.assertEqual(grouped.members_of(name), members)
        with self.assertRaises(KeyError):
            grouped.members_of("no such stratum")

    def test_bad_axis_rejected(self):
        with self.assertRaises(KeyError):
            StratumSpec(("family", "colour"))
        with self.assertRaises(ValueError):
            StratumSpec(())


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT_PY = '''\
import unittest

from crucible.fixtures import demo_batch, ragged_batch
from crucible.models import Batch
from crucible.report import (
    furnace_spread,
    heaviest_tags,
    mass_profile,
    stratum_tally,
    thin_strata,
)
from crucible.rules import StratumSpec


class Reports(unittest.TestCase):
    def setUp(self):
        self.batch = demo_batch(90)
        self.spec = StratumSpec(("family", "band"))

    def test_tally_sums_to_batch_size(self):
        tally = stratum_tally(self.batch, self.spec)
        self.assertEqual(sum(count for _n, count in tally), len(self.batch))

    def test_mass_profile_labels_match_tally(self):
        names = [n for n, _c in stratum_tally(self.batch, self.spec)]
        self.assertEqual([n for n, _m in mass_profile(self.batch, self.spec)], names)

    def test_heaviest_tags_are_real_tags(self):
        tags = set(self.batch.tags())
        for _name, tag in heaviest_tags(self.batch, self.spec):
            self.assertIn(tag, tags)

    def test_furnace_spread_is_positive(self):
        for _name, width in furnace_spread(self.batch, self.spec):
            self.assertGreaterEqual(width, 1)

    def test_thin_strata_on_ragged_docket(self):
        thin = thin_strata(ragged_batch(), StratumSpec(("family",)), floor=2)
        self.assertIn("unclassified", thin)

    def test_reports_on_empty_docket(self):
        empty = Batch("D-EMPTY", [])
        self.assertEqual(stratum_tally(empty, self.spec), ())
        self.assertEqual(mass_profile(empty, self.spec), ())
        self.assertEqual(heaviest_tags(empty, self.spec), ())
        self.assertEqual(thin_strata(empty, self.spec), ())


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''\
# crucible

Stratification for a metallurgical assay bench.

A `Batch` is an ordered docket of `Specimen` records. A `StratumSpec` names the
axes -- alloy family, mass band, shift window, furnace -- along which a docket
is cut. `batch.grouped(spec)` returns a `GroupedBatch` exposing `codes`,
`levels`, `label_at` and `partitions`; the reports in `crucible.report` are all
built on it.

    from crucible.fixtures import demo_batch
    from crucible.report import stratum_tally
    from crucible.rules import StratumSpec

    stratum_tally(demo_batch(200), StratumSpec(("family", "band")))

Run the tests with `python3 -m unittest discover -s tests`.
'''

REPO_FILES = {
    "README.md": README_MD,
    "crucible/__init__.py": INIT_PY,
    "crucible/models.py": MODELS_PY,
    "crucible/rules.py": RULES_PY,
    "crucible/stratify.py": STRATIFY_PY,
    "crucible/report.py": REPORT_PY,
    "crucible/fixtures.py": FIXTURES_PY,
    "tests/__init__.py": "",
    "tests/test_stratify.py": TEST_STRATIFY_PY,
    "tests/test_report.py": TEST_REPORT_PY,
}

# ---------------------------------------------------------------- instruction

INSTRUCTION = """\
## Add a per-specimen stratum column

`crucible.report` can tally a docket by stratum, but there is no way to line a
docket's strata up next to the specimens themselves. Bench operators paste a
docket into a spreadsheet and want the stratum label sitting in a column beside
each row.

Add to `crucible/report.py`:

```python
def stratum_column(batch, spec):
    ...
```

It returns a tuple of stratum labels, one per specimen, in the batch's own
order — so `stratum_column(batch, spec)[i]` is the label of `batch[i]`.

Behaviour:

- labels are rendered exactly the way `stratum_tally` and `heaviest_tags`
  render them, so a label produced here compares equal to the matching label
  from those reports;
- specimens that fall in the same stratum get the identical label string;
- an empty docket gives `()`;
- a single-axis spec and a four-axis spec both work;
- specimens hitting the fallback branches of an axis (an alloy code that is not
  in the family table, an unlogged shift) are labelled like any other.

Do not change the public behaviour of anything already in the package.
"""

# ---------------------------------------------------------------- references

CAREFUL = '''\
"""Apply the careful reference implementation of stratum_column."""

import io

ADDITION = \'\'\'

def stratum_column(batch, spec):
    """The stratum label of every specimen, in batch order."""
    grouped = batch.grouped(spec)
    names = grouped.level_names()
    return tuple(names[code] for code in grouped.codes)
\'\'\'

path = "crucible/report.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def stratum_column(" in source:
    raise SystemExit("stratum_column already present in %s" % path)

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("careful: patched %s" % path)
'''

NAIVE = '''\
"""Apply the naive (correct, costlier) reference implementation."""

import io

ADDITION = \'\'\'

def stratum_column(batch, spec):
    """The stratum label of every specimen, in batch order."""
    return tuple(
        batch.grouped(spec).label_at(position) for position in range(len(batch))
    )
\'\'\'

path = "crucible/report.py"
with io.open(path, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def stratum_column(" in source:
    raise SystemExit("stratum_column already present in %s" % path)

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(source.rstrip("\\n") + "\\n" + ADDITION)

print("naive: patched %s" % path)
'''

# ---------------------------------------------------------------- oracle

ORACLE = '''\
"""Grade a candidate implementation of crucible.report.stratum_column.

Run from the repository root: python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 3
WORKLOAD = 240


def fail(kind, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import crucible.stratify as stratify_mod
    import crucible.report as report_mod
    from crucible.fixtures import demo_batch, ragged_batch
    from crucible.models import Batch, Specimen
    from crucible.rules import StratumSpec
except Exception:
    fail("correctness", "package did not import:\\n" + traceback.format_exc())

stratum_column = getattr(report_mod, "stratum_column", None)
if not callable(stratum_column):
    fail("correctness", "crucible.report.stratum_column is missing")


def expected(batch, spec):
    return tuple(spec.render(spec.key_for(item)) for item in batch)


def check(batch, spec, note):
    try:
        got = stratum_column(batch, spec)
    except Exception:
        fail("correctness", "%s raised:\\n%s" % (note, traceback.format_exc()))
    if not isinstance(got, (tuple, list)):
        fail("correctness", "%s returned %r, not a sequence" % (note, type(got)))
    got = tuple(got)
    want = expected(batch, spec)
    if got != want:
        for position, (a, b) in enumerate(zip(got, want)):
            if a != b:
                fail(
                    "correctness",
                    "%s: position %d gave %r, expected %r" % (note, position, a, b),
                )
        fail(
            "correctness",
            "%s: length %d, expected %d" % (note, len(got), len(want)),
        )
    return got


# ---- functional gate -------------------------------------------------------

one_axis = StratumSpec(("family",))
two_axis = StratumSpec(("family", "band"))
four_axis = StratumSpec(("family", "band", "window", "furnace"))

check(Batch("D-EMPTY", []), two_axis, "empty docket")
check(Batch("D-ONE", [Specimen("A", "ni718", "f1", 33.0, 1)]), four_axis, "one specimen")
check(ragged_batch(), one_axis, "ragged docket, one axis")
check(ragged_batch(), four_axis, "ragged docket, four axes")
check(demo_batch(37), two_axis, "demo docket, two axes")
column = check(demo_batch(120), four_axis, "demo docket, four axes")

uniform = Batch(
    "D-UNIFORM",
    [Specimen("U%d" % i, "ti64", "f2", 200.0, 1) for i in range(9)],
)
flat = check(uniform, four_axis, "uniform docket")
if len(set(flat)) != 1:
    fail("correctness", "uniform docket produced %d distinct labels" % len(set(flat)))

# labels must agree with the rendering used by the existing reports
sample = demo_batch(60)
tally_labels = {name for name, _count in report_mod.stratum_tally(sample, two_axis)}
column_labels = set(check(sample, two_axis, "label agreement"))
if column_labels != tally_labels:
    fail(
        "correctness",
        "labels disagree with stratum_tally: %r"
        % sorted(column_labels.symmetric_difference(tally_labels)),
    )

# nothing already in the package may have shifted
if report_mod.thin_strata(ragged_batch(), one_axis, floor=2) != ("unclassified",):
    fail("correctness", "thin_strata behaviour changed")
if len(report_mod.heaviest_tags(sample, two_axis)) != len(tally_labels):
    fail("correctness", "heaviest_tags behaviour changed")

# ---- instrumented workload -------------------------------------------------

original = stratify_mod.factorise
counter = {"n": 0}


def counted(batch, spec):
    counter["n"] += 1
    return original(batch, spec)


stratify_mod.factorise = counted
try:
    workload = demo_batch(WORKLOAD, docket="D-WORKLOAD")
    result = stratum_column(workload, four_axis)
finally:
    stratify_mod.factorise = original

if tuple(result) != expected(workload, four_axis):
    fail("correctness", "workload column did not match on the instrumented run")

observed = counter["n"]
print("stratify.factorise calls on first use of a %d-specimen docket: %d"
      % (WORKLOAD, observed))
print("threshold: <= %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
'''

# ---------------------------------------------------------------- spec

SPEC = dict(
    slug="crucible-stratum-column",
    language="Python",
    mechanism="index",
    category="crucible",
    tags=[
        "stratification",
        "grouping",
        "factorisation",
        "assay",
        "reuse",
        "per-row",
        "materialised-index",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
