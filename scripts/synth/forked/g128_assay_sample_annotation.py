"""Benchmark task: platelab -- annotate sample series with well metadata.

Forked contract (not the domain) from a mapper that memoises a column->attribute
map while a per-row, name-resolving feature re-derives it on every row.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""platelab -- microplate layouts and sample-series reduction."""

from .wells import ROW_LETTERS, Well, well_positions, position_of, reagent_of
from .plate import PlateLayout, build_layout
from .series import Sample

__version__ = "0.7.2"

__all__ = [
    "ROW_LETTERS",
    "Well",
    "well_positions",
    "position_of",
    "reagent_of",
    "PlateLayout",
    "build_layout",
    "Sample",
]
'''

WELLS_PY = '''"""Well records and the small helpers that address them by code."""

from dataclasses import dataclass

ROW_LETTERS = "ABCDEFGHIJKLMNOP"


@dataclass(frozen=True)
class Well:
    """One addressable well of a plate."""

    code: str
    reagent: str
    row: str
    column: int
    control: bool = False

    @property
    def label(self):
        return "%s%02d" % (self.row, self.column)


def well_positions(layout):
    """Map every well code in ``layout`` to its ordinal position."""
    return {well.code: position for position, well in enumerate(layout.wells)}


def position_of(layout, code):
    """Ordinal position of the well addressed by ``code``."""
    return well_positions(layout)[code]


def reagent_of(layout, code):
    """Reagent loaded into the well addressed by ``code``."""
    return layout.wells[position_of(layout, code)].reagent


def parse_code(code):
    """Split a well code such as ``"C07"`` into ``("C", 7)``."""
    letter = code[0].upper()
    if letter not in ROW_LETTERS:
        raise ValueError("bad row letter in %r" % (code,))
    return letter, int(code[1:])
'''

PLATE_PY = '''"""Plate layouts."""

from . import wells as _wells
from .wells import ROW_LETTERS, Well


class PlateLayout:
    """An ordered collection of wells addressed by code."""

    def __init__(self, name, wells):
        self.name = name
        self.wells = list(wells)
        self._positions = None

    def well_index(self):
        if self._positions is None:
            self._positions = _wells.well_positions(self)
        return self._positions

    def well(self, code):
        return self.wells[self.well_index()[code]]

    def has(self, code):
        return code in self.well_index()

    def codes(self):
        return [well.code for well in self.wells]

    def controls(self):
        return [well for well in self.wells if well.control]

    def rows(self):
        seen = []
        for well in self.wells:
            if well.row not in seen:
                seen.append(well.row)
        return seen

    def invalidate(self):
        self._positions = None

    def __len__(self):
        return len(self.wells)

    def __repr__(self):
        return "<PlateLayout %s wells=%d>" % (self.name, len(self.wells))


def build_layout(name, rows, columns, reagents=None, controls=()):
    """Build a rectangular plate layout, row-major."""
    reagents = reagents or {}
    controls = set(controls)
    made = []
    for r in range(rows):
        letter = ROW_LETTERS[r]
        for c in range(1, columns + 1):
            code = "%s%02d" % (letter, c)
            made.append(
                Well(
                    code=code,
                    reagent=reagents.get(code, "buffer"),
                    row=letter,
                    column=c,
                    control=code in controls,
                )
            )
    return PlateLayout(name, made)
'''

SERIES_PY = '''"""Reduction of raw sample series against a plate layout."""

from dataclasses import dataclass

from .wells import position_of, reagent_of


@dataclass
class Sample:
    """One reading taken from one well on one cycle."""

    code: str
    cycle: int
    value: float


def raw_pairs(layout, samples):
    """Pair every sample with the ordinal position of its well."""
    index = layout.well_index()
    return [(index[sample.code], sample.value) for sample in samples]


def baseline(layout, samples):
    """Mean value across the samples that landed in control wells."""
    index = layout.well_index()
    control_positions = {index[well.code] for well in layout.controls()}
    picked = [s.value for s in samples if index[s.code] in control_positions]
    if not picked:
        return 0.0
    return sum(picked) / len(picked)


def corrected(layout, samples):
    """Subtract the control baseline from every sample."""
    shift = baseline(layout, samples)
    index = layout.well_index()
    out = []
    for sample in samples:
        well = layout.wells[index[sample.code]]
        out.append((well.label, round(sample.value - shift, 6)))
    return out


def reagent_totals(layout, samples):
    """Sum sample values per reagent."""
    index = layout.well_index()
    totals = {}
    for sample in samples:
        reagent = layout.wells[index[sample.code]].reagent
        totals[reagent] = totals.get(reagent, 0.0) + sample.value
    return totals


def cycle_span(samples):
    """Lowest and highest cycle seen in ``samples``."""
    if not samples:
        return (0, 0)
    cycles = [s.cycle for s in samples]
    return (min(cycles), max(cycles))


def describe_well(layout, code):
    """One-line human description of a single well."""
    return "%s <- %s (slot %d)" % (code, reagent_of(layout, code), position_of(layout, code))
'''

MANIFEST_PY = '''"""Validation of hand-written plate manifests."""

from .wells import position_of


def check_manifest(layout, entries):
    """Report every disagreement between ``entries`` and ``layout``."""
    problems = []
    known = set(layout.codes())
    for entry in entries:
        code = entry.get("code")
        if code not in known:
            problems.append("unknown well %s" % (code,))
            continue
        declared = entry.get("slot")
        if declared is not None and declared != position_of(layout, code):
            problems.append("slot mismatch for %s" % (code,))
        reagent = entry.get("reagent")
        if reagent is not None and reagent != layout.well(code).reagent:
            problems.append("reagent mismatch for %s" % (code,))
    return problems
'''

TESTS_PY = '''import unittest

from platelab import build_layout, well_positions, position_of, reagent_of
from platelab.manifest import check_manifest
from platelab.series import (
    Sample,
    baseline,
    corrected,
    cycle_span,
    describe_well,
    raw_pairs,
    reagent_totals,
)


def demo_layout():
    return build_layout(
        "demo",
        rows=2,
        columns=3,
        reagents={"A01": "tris", "A02": "tris", "B03": "edta"},
        controls=("A03", "B01"),
    )


class WellTests(unittest.TestCase):
    def test_codes_are_row_major(self):
        layout = demo_layout()
        self.assertEqual(
            layout.codes(), ["A01", "A02", "A03", "B01", "B02", "B03"]
        )

    def test_positions(self):
        layout = demo_layout()
        self.assertEqual(well_positions(layout)["B02"], 4)
        self.assertEqual(position_of(layout, "A03"), 2)

    def test_reagent_lookup(self):
        layout = demo_layout()
        self.assertEqual(reagent_of(layout, "A01"), "tris")
        self.assertEqual(reagent_of(layout, "B02"), "buffer")

    def test_label(self):
        layout = demo_layout()
        self.assertEqual(layout.well("B03").label, "B03")

    def test_index_is_stable(self):
        layout = demo_layout()
        self.assertIs(layout.well_index(), layout.well_index())
        layout.invalidate()
        self.assertEqual(layout.well_index()["B03"], 5)

    def test_rows(self):
        self.assertEqual(demo_layout().rows(), ["A", "B"])


class SeriesTests(unittest.TestCase):
    def samples(self):
        return [
            Sample("A01", 1, 10.0),
            Sample("A03", 1, 2.0),
            Sample("B01", 1, 4.0),
            Sample("B03", 2, 9.0),
        ]

    def test_raw_pairs(self):
        layout = demo_layout()
        self.assertEqual(
            raw_pairs(layout, self.samples()), [(0, 10.0), (2, 2.0), (3, 4.0), (5, 9.0)]
        )

    def test_baseline(self):
        self.assertEqual(baseline(demo_layout(), self.samples()), 3.0)

    def test_baseline_without_controls(self):
        layout = build_layout("plain", rows=1, columns=2)
        self.assertEqual(baseline(layout, [Sample("A01", 1, 5.0)]), 0.0)

    def test_corrected(self):
        layout = demo_layout()
        self.assertEqual(
            corrected(layout, self.samples()),
            [("A01", 7.0), ("A03", -1.0), ("B01", 1.0), ("B03", 6.0)],
        )

    def test_reagent_totals(self):
        layout = demo_layout()
        self.assertEqual(
            reagent_totals(layout, self.samples()),
            {"tris": 10.0, "buffer": 6.0, "edta": 9.0},
        )

    def test_cycle_span(self):
        self.assertEqual(cycle_span(self.samples()), (1, 2))
        self.assertEqual(cycle_span([]), (0, 0))

    def test_describe_well(self):
        self.assertEqual(describe_well(demo_layout(), "B03"), "B03 <- edta (slot 5)")


class ManifestTests(unittest.TestCase):
    def test_clean_manifest(self):
        layout = demo_layout()
        entries = [{"code": "A01", "slot": 0, "reagent": "tris"}]
        self.assertEqual(check_manifest(layout, entries), [])

    def test_problems(self):
        layout = demo_layout()
        entries = [
            {"code": "Z09"},
            {"code": "A02", "slot": 4},
            {"code": "B03", "reagent": "tris"},
        ]
        self.assertEqual(
            check_manifest(layout, entries),
            ["unknown well Z09", "slot mismatch for A02", "reagent mismatch for B03"],
        )


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# platelab

Plate layouts and sample-series reduction for microplate assays.

```python
from platelab import build_layout
from platelab.series import Sample, corrected

layout = build_layout("run-14", rows=8, columns=12, controls=("A01", "H12"))
corrected(layout, [Sample("A01", 1, 0.31)])
```

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Annotate a sample series with the metadata of its wells

Add `annotate_samples(layout, samples)` to `platelab/series.py`.

It takes a `PlateLayout` and a list of `Sample` records and returns a list of
dictionaries, one per sample, in the same order the samples were given.

Each dictionary has exactly these keys:

- `code` -- the sample's well code
- `label` -- the plate label of that well, such as `"C07"`
- `reagent` -- the reagent loaded into that well
- `cycle` -- the sample's cycle
- `value` -- the sample's value

A sample whose code does not appear in the layout is left out of the result
entirely; it is not an error.

Nothing else in the package changes.
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

CAREFUL = '''#!/usr/bin/env python3
"""Reference implementation (careful). Run from the repository root."""

import io
import os

ADDITION = \'\'\'

def annotate_samples(layout, samples):
    """Attach well metadata to every sample of a series."""
    index = layout.well_index()
    wells = layout.wells
    rows = []
    for sample in samples:
        position = index.get(sample.code)
        if position is None:
            continue
        well = wells[position]
        rows.append(
            {
                "code": sample.code,
                "label": well.label,
                "reagent": well.reagent,
                "cycle": sample.cycle,
                "value": sample.value,
            }
        )
    return rows
\'\'\'

path = os.path.join("platelab", "series.py")
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def annotate_samples(" not in text:
    text = text.rstrip("\\n") + "\\n" + ADDITION

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied careful -> %s" % path)
'''

NAIVE = '''#!/usr/bin/env python3
"""Reference implementation (naive but correct). Run from the repository root."""

import io
import os

ADDITION = \'\'\'

def annotate_samples(layout, samples):
    """Attach well metadata to every sample of a series."""
    rows = []
    for sample in samples:
        try:
            position = position_of(layout, sample.code)
        except KeyError:
            continue
        well = layout.wells[position]
        rows.append(
            {
                "code": sample.code,
                "label": well.label,
                "reagent": well.reagent,
                "cycle": sample.cycle,
                "value": sample.value,
            }
        )
    return rows
\'\'\'

path = os.path.join("platelab", "series.py")
with io.open(path, "r", encoding="utf-8") as handle:
    text = handle.read()

if "def annotate_samples(" not in text:
    text = text.rstrip("\\n") + "\\n" + ADDITION

with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(text)

print("applied naive -> %s" % path)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''#!/usr/bin/env python3
"""Grader. Run from the repository root: python3 oracle.py"""

import sys
import traceback

sys.path.insert(0, ".")

import platelab
import platelab.wells
import platelab.plate
import platelab.series

THRESHOLD = 4


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


annotate = getattr(platelab.series, "annotate_samples", None)
if not callable(annotate):
    fail("correctness", "platelab.series.annotate_samples is missing")

Sample = platelab.series.Sample
build_layout = platelab.plate.build_layout

# ---------------------------------------------------------------- functional
try:
    layout = build_layout(
        "gate",
        rows=2,
        columns=3,
        reagents={"A01": "tris", "B02": "edta"},
        controls=("A03",),
    )
    given = [
        Sample("B02", 3, 1.5),
        Sample("ZZ99", 3, 9.0),
        Sample("A01", 4, 2.25),
        Sample("A01", 5, 0.0),
    ]
    expected = [
        {"code": "B02", "label": "B02", "reagent": "edta", "cycle": 3, "value": 1.5},
        {"code": "A01", "label": "A01", "reagent": "tris", "cycle": 4, "value": 2.25},
        {"code": "A01", "label": "A01", "reagent": "tris", "cycle": 5, "value": 0.0},
    ]
    got = annotate(layout, given)
except Exception:
    fail("correctness", traceback.format_exc())

if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % (type(got),))
if got != expected:
    fail("correctness", "annotate_samples returned %r\\nexpected %r" % (got, expected))

try:
    if annotate(layout, []) != []:
        fail("correctness", "empty series must annotate to an empty list")
    only_unknown = annotate(layout, [Sample("QQ01", 1, 1.0)])
    if only_unknown != []:
        fail("correctness", "unknown codes must be dropped, got %r" % (only_unknown,))
    wide = build_layout("wide", rows=4, columns=6)
    wide_rows = annotate(wide, [Sample("D06", 9, -3.5), Sample("A01", 9, 1.0)])
    if wide_rows != [
        {"code": "D06", "label": "D06", "reagent": "buffer", "cycle": 9, "value": -3.5},
        {"code": "A01", "label": "A01", "reagent": "buffer", "cycle": 9, "value": 1.0},
    ]:
        fail("correctness", "wide layout annotated wrongly: %r" % (wide_rows,))
except SystemExit:
    raise
except Exception:
    fail("correctness", traceback.format_exc())

# ---------------------------------------------------------------- instrument
calls = {"n": 0}
original = platelab.wells.well_positions


def counted(layout_arg):
    calls["n"] += 1
    return original(layout_arg)


platelab.wells.well_positions = counted
try:
    work_layout = build_layout("work", rows=8, columns=12)
    codes = work_layout.codes()
    series = [
        Sample(codes[i % len(codes)], 1 + i // len(codes), float(i) / 8.0)
        for i in range(480)
    ]
    calls["n"] = 0
    try:
        produced = annotate(work_layout, series)
    except Exception:
        fail("correctness", traceback.format_exc())
finally:
    platelab.wells.well_positions = original

if len(produced) != len(series):
    fail("correctness", "workload produced %d rows, expected %d"
         % (len(produced), len(series)))

observed = calls["n"]
print("samples: %d" % len(series))
print("well_positions builds: %d" % observed)
print("threshold: <= %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="assay-sample-annotation",
    language="Python",
    mechanism="cache",
    category="assay",
    tags=[
        "assay",
        "microplate",
        "layout",
        "lookup-table",
        "per-row",
        "memoisation",
        "helper-reuse",
    ],
    instruction=INSTRUCTION,
    repo_files={
        "platelab/__init__.py": INIT_PY,
        "platelab/wells.py": WELLS_PY,
        "platelab/plate.py": PLATE_PY,
        "platelab/series.py": SERIES_PY,
        "platelab/manifest.py": MANIFEST_PY,
        "tests/__init__.py": "",
        "tests/test_platelab.py": TESTS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
