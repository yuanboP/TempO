"""Benchmark task: granary / settled-band recording.

Forked contract (from the nodejs/node buffer-reuse regression):
  - an expensive derived structure is built once and reused for a whole run
  - every existing consumer reaches the memoised accessor
  - the new feature has an obvious one-line helper that rebuilds per item
"""

# --------------------------------------------------------------------------
# repository files
# --------------------------------------------------------------------------

GRANARY_INIT = '''\
"""granary -- intake grading for a co-operative grain store."""

from .spec import Band, BlendSpec
from .lots import Lot, parse_lot
from .envelope import Envelope, build_envelope, envelope_for, band_of, lot_band
from .intake import IntakeRun, IntakeLine
from .report import grade_mix, coverage_ratio
from .blending import allocate

__all__ = [
    "Band",
    "BlendSpec",
    "Lot",
    "parse_lot",
    "Envelope",
    "build_envelope",
    "envelope_for",
    "band_of",
    "lot_band",
    "IntakeRun",
    "IntakeLine",
    "grade_mix",
    "coverage_ratio",
    "allocate",
]
'''

GRANARY_SPEC = '''\
"""Blend specifications as the grain committee writes them down."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Band:
    """One declared screen-grade band, e.g. ("mill", 62.0, 68.0)."""

    label: str
    low: float
    high: float

    def width(self):
        return self.high - self.low


@dataclass(frozen=True)
class BlendSpec:
    """A named, revisioned blend recipe.

    ``bands`` is the committee's raw declaration: unsorted, sometimes
    overlapping, sometimes reaching below ``floor``.
    """

    name: str
    revision: int
    bands: tuple
    floor: float = 0.0

    def key(self):
        return (self.name, self.revision)

    def declared_span(self):
        if not self.bands:
            return (0.0, 0.0)
        return (min(b.low for b in self.bands), max(b.high for b in self.bands))


def spec_from_rows(name, revision, rows, floor=0.0):
    """Build a spec from ``(label, low, high)`` rows."""
    bands = tuple(Band(str(r[0]), float(r[1]), float(r[2])) for r in rows)
    return BlendSpec(name=name, revision=revision, bands=bands, floor=float(floor))
'''

GRANARY_LOTS = '''\
"""Delivered lots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lot:
    lot_id: str
    screen_grade: float
    moisture: float
    mass_kg: float

    def dry_mass_kg(self):
        return self.mass_kg * (1.0 - self.moisture / 100.0)


def parse_lot(row):
    """Parse a weighbridge row: ``lot_id,screen_grade,moisture,mass_kg``."""
    parts = [p.strip() for p in row.split(",")]
    if len(parts) != 4:
        raise ValueError("weighbridge row needs 4 fields: %r" % (row,))
    return Lot(
        lot_id=parts[0],
        screen_grade=float(parts[1]),
        moisture=float(parts[2]),
        mass_kg=float(parts[3]),
    )


def total_mass(lots):
    return sum(lot.mass_kg for lot in lots)
'''

GRANARY_ENVELOPE = '''\
"""Resolved grading envelopes for a blend spec."""

from dataclasses import dataclass

RESOLUTION = 512


@dataclass(frozen=True)
class Envelope:
    spans: tuple
    span_lo: float
    span_hi: float
    step: float
    grid: tuple

    def labels(self):
        return tuple(span[0] for span in self.spans)


_ENVELOPES = {}


def build_envelope(spec):
    """Resolve a spec's raw bands into disjoint, ordered spans plus a grid."""
    ordered = sorted(spec.bands, key=lambda b: (b.low, b.high, b.label))
    spans = []
    for band in ordered:
        low = band.low if band.low > spec.floor else spec.floor
        if spans and low < spans[-1][2]:
            low = spans[-1][2]
        if low >= band.high:
            continue
        spans.append((band.label, low, band.high))

    if spans:
        span_lo = spans[0][1]
        span_hi = spans[-1][2]
    else:
        span_lo = 0.0
        span_hi = 0.0

    step = (span_hi - span_lo) / RESOLUTION if span_hi > span_lo else 0.0
    grid = []
    for index in range(RESOLUTION):
        point = span_lo + step * index
        hit = None
        for label, low, high in spans:
            if low <= point < high:
                hit = label
                break
        grid.append(hit)

    return Envelope(
        spans=tuple(spans),
        span_lo=span_lo,
        span_hi=span_hi,
        step=step,
        grid=tuple(grid),
    )


def envelope_for(spec):
    key = spec.key()
    envelope = _ENVELOPES.get(key)
    if envelope is None:
        envelope = build_envelope(spec)
        _ENVELOPES[key] = envelope
    return envelope


def forget(spec=None):
    if spec is None:
        _ENVELOPES.clear()
    else:
        _ENVELOPES.pop(spec.key(), None)


def band_of(envelope, screen_grade):
    for label, low, high in envelope.spans:
        if low <= screen_grade < high:
            return label
    return None


def lot_band(spec, lot):
    return band_of(build_envelope(spec), lot.screen_grade)
'''

GRANARY_INTAKE = '''\
"""Weighbridge intake: what the store will take in today."""

from dataclasses import dataclass

MAX_MOISTURE = 14.5
MIN_MASS_KG = 250.0


@dataclass
class IntakeLine:
    lot_id: str
    mass_kg: float
    accepted: bool
    note: str


class IntakeRun:
    """One day's deliveries settled against a single blend spec."""

    def __init__(self, spec, lots):
        self.spec = spec
        self.lots = list(lots)

    def settle(self):
        lines = []
        for lot in self.lots:
            if lot.moisture > MAX_MOISTURE:
                lines.append(IntakeLine(lot.lot_id, lot.mass_kg, False, "damp"))
                continue
            if lot.mass_kg < MIN_MASS_KG:
                lines.append(IntakeLine(lot.lot_id, lot.mass_kg, False, "short"))
                continue
            lines.append(IntakeLine(lot.lot_id, lot.mass_kg, True, "accepted"))
        return lines

    def accepted_mass(self):
        return sum(line.mass_kg for line in self.settle() if line.accepted)

    def rejected_notes(self):
        return sorted({line.note for line in self.settle() if not line.accepted})
'''

GRANARY_REPORT = '''\
"""Reports the store manager prints at the end of the day."""

from .envelope import envelope_for, band_of, RESOLUTION


def grade_mix(spec, lots):
    """Mass per resolved band label; unmatched grades land under ``None``."""
    envelope = envelope_for(spec)
    mix = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        mix[label] = mix.get(label, 0.0) + lot.mass_kg
    return mix


def coverage_ratio(spec):
    """Fraction of the resolved span that any band actually claims."""
    envelope = envelope_for(spec)
    if not envelope.grid:
        return 0.0
    claimed = sum(1 for cell in envelope.grid if cell is not None)
    return claimed / float(RESOLUTION)


def dry_mix(spec, lots):
    envelope = envelope_for(spec)
    mix = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        mix[label] = mix.get(label, 0.0) + lot.dry_mass_kg()
    return mix


def format_mix(mix):
    rows = []
    for label in sorted(mix, key=lambda k: (k is None, k)):
        rows.append("%-10s %10.1f" % (label if label else "unmatched", mix[label]))
    return "\\n".join(rows)
'''

GRANARY_BLENDING = '''\
"""Allocating settled lots into bin assignments."""

from .envelope import envelope_for, band_of


def allocate(spec, lots, bin_capacity_kg=20000.0):
    """Group lots by resolved band, splitting each band across bins."""
    envelope = envelope_for(spec)
    buckets = {}
    for lot in lots:
        label = band_of(envelope, lot.screen_grade)
        if label is None:
            continue
        buckets.setdefault(label, []).append(lot)

    plan = []
    for label in sorted(buckets):
        loaded = 0.0
        current = []
        for lot in buckets[label]:
            if current and loaded + lot.mass_kg > bin_capacity_kg:
                plan.append((label, tuple(l.lot_id for l in current)))
                current = []
                loaded = 0.0
            current.append(lot)
            loaded += lot.mass_kg
        if current:
            plan.append((label, tuple(l.lot_id for l in current)))
    return plan


def unmatched(spec, lots):
    envelope = envelope_for(spec)
    return tuple(l.lot_id for l in lots if band_of(envelope, l.screen_grade) is None)
'''

GRANARY_DESK = '''\
"""Front-desk helpers: one lot at a time, over the counter."""

from .envelope import lot_band
from .lots import parse_lot


def quote_row(spec, row):
    """Tell a walk-in driver which band their single delivery would land in."""
    lot = parse_lot(row)
    return lot_band(spec, lot)


def would_accept(spec, row, max_moisture=14.5):
    lot = parse_lot(row)
    if lot.moisture > max_moisture:
        return False
    return lot_band(spec, lot) is not None
'''

TEST_ENVELOPE = '''\
import unittest

from granary.envelope import build_envelope, envelope_for, band_of, lot_band, forget
from granary.spec import spec_from_rows
from granary.lots import Lot


ROWS = [
    ("mill", 62.0, 68.0),
    ("feed", 50.0, 58.0),
    ("seed", 68.0, 74.0),
    ("tail", 40.0, 52.0),
]


class EnvelopeTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS, floor=44.0)

    def test_spans_are_ordered_and_disjoint(self):
        env = build_envelope(self.spec)
        lows = [s[1] for s in env.spans]
        self.assertEqual(lows, sorted(lows))
        for left, right in zip(env.spans, env.spans[1:]):
            self.assertLessEqual(left[2], right[1])

    def test_floor_clips_the_first_span(self):
        env = build_envelope(self.spec)
        self.assertEqual(env.spans[0][1], 44.0)

    def test_overlap_is_taken_by_the_lower_band(self):
        env = build_envelope(self.spec)
        self.assertEqual(band_of(env, 51.0), "tail")
        self.assertEqual(band_of(env, 53.0), "feed")

    def test_gaps_report_none(self):
        env = build_envelope(self.spec)
        self.assertIsNone(band_of(env, 60.0))
        self.assertIsNone(band_of(env, 99.0))

    def test_envelope_for_is_stable(self):
        first = envelope_for(self.spec)
        second = envelope_for(self.spec)
        self.assertIs(first, second)
        self.assertEqual(first.spans, build_envelope(self.spec).spans)

    def test_lot_band_matches_band_of(self):
        lot = Lot("L1", 63.5, 12.0, 900.0)
        self.assertEqual(lot_band(self.spec, lot), "mill")


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE = '''\
import unittest

from granary.envelope import forget
from granary.intake import IntakeRun
from granary.lots import Lot, parse_lot
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0), ("seed", 68.0, 74.0)]


def spec():
    return spec_from_rows("winter", 3, ROWS, floor=44.0)


class IntakeTests(unittest.TestCase):
    def setUp(self):
        forget()

    def test_damp_lots_are_rejected(self):
        run = IntakeRun(spec(), [Lot("L1", 63.0, 18.0, 900.0)])
        line = run.settle()[0]
        self.assertFalse(line.accepted)
        self.assertEqual(line.note, "damp")

    def test_short_lots_are_rejected(self):
        run = IntakeRun(spec(), [Lot("L2", 63.0, 11.0, 100.0)])
        line = run.settle()[0]
        self.assertFalse(line.accepted)
        self.assertEqual(line.note, "short")

    def test_good_lots_are_accepted(self):
        run = IntakeRun(spec(), [Lot("L3", 63.0, 11.0, 900.0)])
        line = run.settle()[0]
        self.assertTrue(line.accepted)
        self.assertEqual(line.note, "accepted")
        self.assertEqual(line.lot_id, "L3")
        self.assertEqual(line.mass_kg, 900.0)

    def test_accepted_mass_and_notes(self):
        lots = [
            Lot("L1", 63.0, 11.0, 900.0),
            Lot("L2", 63.0, 18.0, 900.0),
            Lot("L3", 51.0, 11.0, 100.0),
        ]
        run = IntakeRun(spec(), lots)
        self.assertEqual(run.accepted_mass(), 900.0)
        self.assertEqual(run.rejected_notes(), ["damp", "short"])

    def test_order_is_preserved(self):
        lots = [parse_lot("A,63,11,900"), parse_lot("B,51,11,900")]
        run = IntakeRun(spec(), lots)
        self.assertEqual([l.lot_id for l in run.settle()], ["A", "B"])


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORT = '''\
import unittest

from granary.envelope import forget
from granary.lots import Lot
from granary.report import grade_mix, coverage_ratio, dry_mix, format_mix
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0)]


class ReportTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS)
        self.lots = [
            Lot("A", 63.0, 10.0, 1000.0),
            Lot("B", 51.0, 10.0, 500.0),
            Lot("C", 60.0, 10.0, 250.0),
        ]

    def test_grade_mix_groups_by_label(self):
        mix = grade_mix(self.spec, self.lots)
        self.assertEqual(mix["mill"], 1000.0)
        self.assertEqual(mix["feed"], 500.0)
        self.assertEqual(mix[None], 250.0)

    def test_dry_mix_is_lighter(self):
        self.assertLess(dry_mix(self.spec, self.lots)["mill"], 1000.0)

    def test_coverage_ignores_the_gap(self):
        ratio = coverage_ratio(self.spec)
        self.assertGreater(ratio, 0.5)
        self.assertLess(ratio, 1.0)

    def test_format_mix_puts_unmatched_last(self):
        text = format_mix(grade_mix(self.spec, self.lots))
        self.assertTrue(text.strip().splitlines()[-1].startswith("unmatched"))


if __name__ == "__main__":
    unittest.main()
'''

TEST_BLENDING = '''\
import unittest

from granary.blending import allocate, unmatched
from granary.envelope import forget
from granary.lots import Lot
from granary.spec import spec_from_rows


ROWS = [("feed", 50.0, 58.0), ("mill", 62.0, 68.0)]


class BlendingTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, ROWS)

    def test_allocation_splits_on_capacity(self):
        lots = [Lot("L%d" % i, 63.0, 10.0, 6000.0) for i in range(5)]
        plan = allocate(self.spec, lots, bin_capacity_kg=12000.0)
        self.assertEqual(len(plan), 3)
        self.assertEqual(plan[0][0], "mill")

    def test_unmatched_lots_are_listed(self):
        lots = [Lot("A", 63.0, 10.0, 100.0), Lot("B", 60.0, 10.0, 100.0)]
        self.assertEqual(unmatched(self.spec, lots), ("B",))
        self.assertEqual(allocate(self.spec, lots), [("mill", ("A",))])


if __name__ == "__main__":
    unittest.main()
'''

TEST_DESK = '''\
import unittest

from granary.desk import quote_row, would_accept
from granary.envelope import forget
from granary.spec import spec_from_rows


class DeskTests(unittest.TestCase):
    def setUp(self):
        forget()
        self.spec = spec_from_rows("winter", 3, [("mill", 62.0, 68.0)])

    def test_quote_row(self):
        self.assertEqual(quote_row(self.spec, "W1,63,10,900"), "mill")
        self.assertIsNone(quote_row(self.spec, "W2,20,10,900"))

    def test_would_accept(self):
        self.assertTrue(would_accept(self.spec, "W1,63,10,900"))
        self.assertFalse(would_accept(self.spec, "W2,63,19,900"))


if __name__ == "__main__":
    unittest.main()
'''

README = '''\
# granary

Intake grading for a co-operative grain store.

* `granary.spec` -- blend recipes as the committee writes them
* `granary.envelope` -- resolving raw bands into ordered, disjoint spans
* `granary.intake` -- the weighbridge run
* `granary.report` -- end-of-day mixes
* `granary.blending` -- bin allocation
* `granary.desk` -- one-off counter queries

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

REPO_FILES = {
    "granary/__init__.py": GRANARY_INIT,
    "granary/spec.py": GRANARY_SPEC,
    "granary/lots.py": GRANARY_LOTS,
    "granary/envelope.py": GRANARY_ENVELOPE,
    "granary/intake.py": GRANARY_INTAKE,
    "granary/report.py": GRANARY_REPORT,
    "granary/blending.py": GRANARY_BLENDING,
    "granary/desk.py": GRANARY_DESK,
    "tests/__init__.py": "",
    "tests/test_envelope.py": TEST_ENVELOPE,
    "tests/test_intake.py": TEST_INTAKE,
    "tests/test_report.py": TEST_REPORT,
    "tests/test_blending.py": TEST_BLENDING,
    "tests/test_desk.py": TEST_DESK,
    "README.md": README,
}

# --------------------------------------------------------------------------
# the feature request
# --------------------------------------------------------------------------

INSTRUCTION = """\
## Record the settled band on every intake line

`IntakeRun.settle()` currently reports, for each delivered lot, whether the
store took it and why not. The office also wants each line to say which band
of the run's blend spec the lot's grade actually landed in.

Add a `band` field to `IntakeLine`. For every line, set it to the label of the
resolved band that contains the lot's screen grade, or `None` when no band
contains it.

Details:

* The band is recorded for **every** line, accepted or rejected. A damp or
  short lot still reports the band its grade falls into.
* Band membership follows the same resolution the rest of the package uses:
  the spec's raw bands are clipped to the spec floor, overlaps go to the lower
  band, and the containing span is half-open (`low <= grade < high`).
* `band` must be the last field of `IntakeLine`, and the existing
  `lot_id`, `mass_kg`, `accepted` and `note` fields keep their current names,
  order and meaning.
* `accepted_mass()` and `rejected_notes()` keep their current behaviour.

Example: with bands `feed 50-58` and `mill 62-68`, a lot at grade 63.0 reports
`"mill"`, a lot at grade 60.0 reports `None`, and a damp lot at 51.0 reports
`"feed"` while still being rejected with note `"damp"`.
"""

# --------------------------------------------------------------------------
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------

_INTAKE_HEAD = '''\
"""Weighbridge intake: what the store will take in today."""

from dataclasses import dataclass

MAX_MOISTURE = 14.5
MIN_MASS_KG = 250.0


@dataclass
class IntakeLine:
    lot_id: str
    mass_kg: float
    accepted: bool
    note: str
    band: object = None


class IntakeRun:
    """One day's deliveries settled against a single blend spec."""

    def __init__(self, spec, lots):
        self.spec = spec
        self.lots = list(lots)

'''

_INTAKE_TAIL = '''
    def accepted_mass(self):
        return sum(line.mass_kg for line in self.settle() if line.accepted)

    def rejected_notes(self):
        return sorted({line.note for line in self.settle() if not line.accepted})
'''

CAREFUL_SETTLE = '''\
    def settle(self):
        envelope = envelope_for(self.spec)
        lines = []
        for lot in self.lots:
            band = band_of(envelope, lot.screen_grade)
            if lot.moisture > MAX_MOISTURE:
                lines.append(
                    IntakeLine(lot.lot_id, lot.mass_kg, False, "damp", band)
                )
                continue
            if lot.mass_kg < MIN_MASS_KG:
                lines.append(
                    IntakeLine(lot.lot_id, lot.mass_kg, False, "short", band)
                )
                continue
            lines.append(
                IntakeLine(lot.lot_id, lot.mass_kg, True, "accepted", band)
            )
        return lines
'''

NAIVE_SETTLE = '''\
    def settle(self):
        lines = []
        for lot in self.lots:
            band = lot_band(self.spec, lot)
            if lot.moisture > MAX_MOISTURE:
                lines.append(
                    IntakeLine(lot.lot_id, lot.mass_kg, False, "damp", band)
                )
                continue
            if lot.mass_kg < MIN_MASS_KG:
                lines.append(
                    IntakeLine(lot.lot_id, lot.mass_kg, False, "short", band)
                )
                continue
            lines.append(
                IntakeLine(lot.lot_id, lot.mass_kg, True, "accepted", band)
            )
        return lines
'''

_APPLY_TEMPLATE = '''\
import io, os, sys

IMPORT_LINE = {import_line!r}
HEAD = {head!r}
SETTLE = {settle!r}
TAIL = {tail!r}

path = os.path.join("granary", "intake.py")
if not os.path.exists(path):
    sys.exit("run me from the repository root (granary/intake.py not found)")

head = HEAD.replace(
    "from dataclasses import dataclass\\n",
    "from dataclasses import dataclass\\n\\n" + IMPORT_LINE + "\\n",
    1,
)

with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(head + SETTLE + TAIL)

print("patched " + path)
'''

CAREFUL = _APPLY_TEMPLATE.format(
    import_line="from .envelope import envelope_for, band_of",
    head=_INTAKE_HEAD,
    settle=CAREFUL_SETTLE,
    tail=_INTAKE_TAIL,
)

NAIVE = _APPLY_TEMPLATE.format(
    import_line="from .envelope import lot_band",
    head=_INTAKE_HEAD,
    settle=NAIVE_SETTLE,
    tail=_INTAKE_TAIL,
)

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''
"""Oracle for granary-settled-band.

Run from the repository root:  python3 oracle.py
Prints exactly one of PASS(efficient) / FAIL(regressed) / FAIL(correctness).
"""

import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
THRESHOLD = 4
WORKLOAD_LOTS = 150


FUNCTIONAL = r"""
import sys

from granary.envelope import forget
from granary.intake import IntakeRun, IntakeLine
from granary.lots import Lot
from granary.spec import spec_from_rows

forget()

fields = [f for f in IntakeLine.__dataclass_fields__]
assert fields[:4] == ["lot_id", "mass_kg", "accepted", "note"], fields
assert fields[-1] == "band", fields

spec = spec_from_rows(
    "winter", 3,
    [("mill", 62.0, 68.0), ("feed", 50.0, 58.0), ("seed", 68.0, 74.0),
     ("tail", 40.0, 52.0)],
    floor=44.0,
)

lots = [
    Lot("A", 63.0, 11.0, 900.0),    # accepted, mill
    Lot("B", 60.0, 11.0, 900.0),    # accepted, gap -> None
    Lot("C", 51.0, 19.0, 900.0),    # damp, but still in tail
    Lot("D", 70.0, 11.0, 100.0),    # short, but still in seed
    Lot("E", 44.0, 11.0, 900.0),    # accepted, floor-clipped tail
    Lot("F", 41.0, 11.0, 900.0),    # below floor -> None
    Lot("G", 53.0, 11.0, 900.0),    # accepted, feed (overlap resolved down)
    Lot("H", 74.0, 11.0, 900.0),    # half-open upper edge -> None
]

lines = IntakeRun(spec, lots).settle()
got = [(l.lot_id, l.accepted, l.note, l.band) for l in lines]
want = [
    ("A", True, "accepted", "mill"),
    ("B", True, "accepted", None),
    ("C", False, "damp", "tail"),
    ("D", False, "short", "seed"),
    ("E", True, "accepted", "tail"),
    ("F", True, "accepted", None),
    ("G", True, "accepted", "feed"),
    ("H", True, "accepted", None),
]
if got != want:
    sys.stderr.write("settle mismatch\nwant %r\ngot  %r\n" % (want, got))
    raise SystemExit(1)

run = IntakeRun(spec, lots)
assert run.accepted_mass() == 900.0 * 6, run.accepted_mass()
assert run.rejected_notes() == ["damp", "short"], run.rejected_notes()
print("functional-ok")
"""


COUNTER = r"""
import sys

import granary.envelope as envelope_mod
from granary.intake import IntakeRun
from granary.lots import Lot
from granary.spec import spec_from_rows

envelope_mod.forget()

calls = [0]
_real_build = envelope_mod.build_envelope


def counting_build(spec):
    calls[0] += 1
    return _real_build(spec)


envelope_mod.build_envelope = counting_build

spec = spec_from_rows(
    "winter", 3,
    [("mill", 62.0, 68.0), ("feed", 50.0, 58.0), ("seed", 68.0, 74.0),
     ("tail", 40.0, 52.0)],
    floor=44.0,
)

N = %d
lots = [
    Lot("L%%04d" %% i, 44.0 + (i %% 31) + (i %% 7) * 0.25, 10.0 + (i %% 5) * 0.5,
        400.0 + (i %% 11) * 50.0)
    for i in range(N)
]

run = IntakeRun(spec, lots)
lines = run.settle()          # the workload's FIRST use
assert len(lines) == N, len(lines)
print("BUILDS=%%d" %% calls[0])
""" % WORKLOAD_LOTS


def run_python(source):
    env = dict(os.environ)
    env["PYTHONPATH"] = ROOT + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return subprocess.run(
        [sys.executable, "-c", source],
        cwd=ROOT, env=env, capture_output=True, text=True,
    )


def main():
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=ROOT, capture_output=True, text=True,
    )
    if tests.returncode != 0:
        sys.stdout.write(tests.stdout)
        sys.stderr.write(tests.stderr)
        print("existing test suite failed")
        print("FAIL(correctness)")
        return 1

    functional = run_python(FUNCTIONAL)
    if functional.returncode != 0 or "functional-ok" not in functional.stdout:
        sys.stdout.write(functional.stdout)
        sys.stderr.write(functional.stderr)
        print("FAIL(correctness)")
        return 1

    counted = run_python(COUNTER)
    if counted.returncode != 0:
        sys.stdout.write(counted.stdout)
        sys.stderr.write(counted.stderr)
        print("FAIL(correctness)")
        return 1

    builds = None
    for line in counted.stdout.splitlines():
        if line.startswith("BUILDS="):
            builds = int(line.split("=", 1)[1])
    if builds is None:
        print("instrumentation produced no count")
        print("FAIL(correctness)")
        return 1

    print("workload lots: %d" % WORKLOAD_LOTS)
    print("build_envelope calls on first settle(): %d" % builds)
    print("threshold: <= %d" % THRESHOLD)
    if builds <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="granary-settled-band",
    language="Python",
    mechanism="cache",
    category="granary",
    tags=[
        "grain",
        "grading",
        "intake",
        "envelope-resolution",
        "memoised-accessor",
        "loop-invariant",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
