"""Benchmark task: survey-drift-report.

Forked contract (facebook/react, keyed child map): an index over a collection is
built once and reused by every consumer; a new feature that reaches the same data
through a per-item convenience helper rebuilds that index on every item.
"""

REPO_FILES = {}

REPO_FILES["cartogram/__init__.py"] = '''
"""Cartogram -- bookkeeping for surveyed parcel sheets and their revisions."""

from .model import BANDS, Parcel, Sheet
from .index import SheetIndex, parcel_at
from .reconcile import Reconciliation, reconcile
from .report import band_of, coverage_report, overlap_report
from .audit import weight_audit

__all__ = [
    "BANDS",
    "Parcel",
    "Sheet",
    "SheetIndex",
    "parcel_at",
    "Reconciliation",
    "reconcile",
    "band_of",
    "coverage_report",
    "overlap_report",
    "weight_audit",
]
'''

REPO_FILES["cartogram/model.py"] = '''
"""Value types for a survey sheet."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Optional, Tuple

BANDS = ("arable", "pasture", "wetland", "timber", "fallow")


@dataclass(frozen=True)
class Parcel:
    """A single surveyed parcel on a sheet."""

    tag: str
    band: str
    weight: int

    def rebanded(self, band: str) -> "Parcel":
        return Parcel(self.tag, band, self.weight)

    def reweighed(self, weight: int) -> "Parcel":
        return Parcel(self.tag, self.band, weight)


@dataclass(frozen=True)
class Sheet:
    """An immutable revision of a survey: an ordered run of parcels."""

    revision: str
    parcels: Tuple[Parcel, ...]

    @classmethod
    def of(cls, revision: str, parcels: Iterable[Parcel]) -> "Sheet":
        return cls(revision, tuple(parcels))

    def __len__(self) -> int:
        return len(self.parcels)

    def __iter__(self):
        return iter(self.parcels)

    def extended(self, parcels: Iterable[Parcel]) -> "Sheet":
        return Sheet(self.revision, self.parcels + tuple(parcels))


def total_weight(parcels: Iterable[Parcel]) -> int:
    return sum(parcel.weight for parcel in parcels)


def first_band(parcels: Iterable[Parcel]) -> Optional[str]:
    for parcel in parcels:
        return parcel.band
    return None
'''

REPO_FILES["cartogram/index.py"] = '''
"""Tag lookup over a sheet."""

from __future__ import annotations

from typing import Dict, Iterable, Optional

from .model import Parcel, Sheet


class SheetIndex:
    """Resolves a parcel tag to the parcel that a sheet records for it.

    A sheet may name the same tag more than once -- a correction filed later in
    the same revision -- and the entry that appears last is the one that counts.
    """

    __slots__ = ("revision", "_by_tag")

    def __init__(self, revision: str, by_tag: Dict[str, Parcel]) -> None:
        self.revision = revision
        self._by_tag = by_tag

    @classmethod
    def build(cls, sheet: Sheet) -> "SheetIndex":
        by_tag: Dict[str, Parcel] = {}
        for parcel in sheet.parcels:
            by_tag[parcel.tag] = parcel
        return cls(sheet.revision, by_tag)

    def get(self, tag: str) -> Optional[Parcel]:
        return self._by_tag.get(tag)

    def has(self, tag: str) -> bool:
        return tag in self._by_tag

    def tags(self) -> Iterable[str]:
        return self._by_tag.keys()

    def parcels(self) -> Iterable[Parcel]:
        return self._by_tag.values()

    def __len__(self) -> int:
        return len(self._by_tag)

    def __contains__(self, tag: object) -> bool:
        return tag in self._by_tag

    def __repr__(self) -> str:
        return "SheetIndex(%r, %d tags)" % (self.revision, len(self._by_tag))


def parcel_at(sheet: Sheet, tag: str) -> Optional[Parcel]:
    """The parcel a sheet records for one tag, or None."""
    return SheetIndex.build(sheet).get(tag)
'''

REPO_FILES["cartogram/reconcile.py"] = '''
"""Comparing one revision of a survey against the next."""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Tuple

from .index import SheetIndex
from .model import Sheet


@dataclass(frozen=True)
class Reconciliation:
    previous: str
    current: str
    entered: Tuple[str, ...]
    retired: Tuple[str, ...]
    rebanded: Tuple[str, ...]

    def is_quiet(self) -> bool:
        return not (self.entered or self.retired or self.rebanded)


def reconcile(previous: Sheet, current: Sheet) -> Reconciliation:
    """Which tags entered, left, or changed band between two revisions."""
    before = SheetIndex.build(previous)
    after = SheetIndex.build(current)

    entered: List[str] = []
    rebanded: List[str] = []
    for tag in after.tags():
        was = before.get(tag)
        now = after.get(tag)
        if was is None:
            entered.append(tag)
        elif was.band != now.band:
            rebanded.append(tag)

    retired = [tag for tag in before.tags() if not after.has(tag)]

    return Reconciliation(
        previous=previous.revision,
        current=current.revision,
        entered=tuple(entered),
        retired=tuple(retired),
        rebanded=tuple(rebanded),
    )


def carried_tags(previous: Sheet, current: Sheet) -> Tuple[str, ...]:
    """Tags present in both revisions, in the order the current sheet lists them."""
    before = SheetIndex.build(previous)
    return tuple(parcel.tag for parcel in current.parcels if before.has(parcel.tag))
'''

REPO_FILES["cartogram/report.py"] = '''
"""Readable summaries built off a survey sheet."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional

from .index import SheetIndex, parcel_at
from .model import Sheet


def coverage_report(sheet: Sheet, tags: Iterable[str]) -> Dict[str, int]:
    """Weight recorded per band, restricted to the tags asked for."""
    known = SheetIndex.build(sheet)
    totals: Dict[str, int] = {}
    for tag in tags:
        parcel = known.get(tag)
        if parcel is None:
            continue
        totals[parcel.band] = totals.get(parcel.band, 0) + parcel.weight
    return totals


def overlap_report(previous: Sheet, current: Sheet) -> Dict[str, List[str]]:
    """Tags the current revision keeps from the previous one, and those it does not."""
    prior = SheetIndex.build(previous)
    kept: List[str] = []
    fresh: List[str] = []
    for parcel in current.parcels:
        if prior.has(parcel.tag):
            kept.append(parcel.tag)
        else:
            fresh.append(parcel.tag)
    return {"kept": kept, "fresh": fresh}


def heaviest_in_band(sheet: Sheet, band: str) -> Optional[str]:
    """Tag of the heaviest parcel filed under one band."""
    known = SheetIndex.build(sheet)
    winner = None
    for parcel in known.parcels():
        if parcel.band != band:
            continue
        if winner is None or parcel.weight > winner.weight:
            winner = parcel
    return None if winner is None else winner.tag


def band_of(sheet: Sheet, tag: str) -> Optional[str]:
    """Band a sheet files one tag under."""
    parcel = parcel_at(sheet, tag)
    return None if parcel is None else parcel.band
'''

REPO_FILES["cartogram/audit.py"] = '''
"""Weight checks run over a whole revision."""

from __future__ import annotations

from typing import Dict, Iterable, List

from .index import SheetIndex
from .model import Sheet, total_weight


def weight_audit(sheet: Sheet, expected: Dict[str, int]) -> List[str]:
    """Tags whose recorded weight disagrees with a filed expectation."""
    known = SheetIndex.build(sheet)
    off: List[str] = []
    for tag, weight in expected.items():
        parcel = known.get(tag)
        if parcel is None or parcel.weight != weight:
            off.append(tag)
    return off


def missing_tags(sheet: Sheet, tags: Iterable[str]) -> List[str]:
    """Tags asked about that the sheet does not record."""
    known = SheetIndex.build(sheet)
    return [tag for tag in tags if not known.has(tag)]


def audited_weight(sheet: Sheet, tags: Iterable[str]) -> int:
    known = SheetIndex.build(sheet)
    return total_weight(p for p in (known.get(t) for t in tags) if p is not None)
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_index.py"] = '''
import unittest

from cartogram.index import SheetIndex, parcel_at
from cartogram.model import Parcel, Sheet


def sheet():
    return Sheet.of(
        "r1",
        [
            Parcel("PL-1", "arable", 40),
            Parcel("PL-2", "timber", 12),
            Parcel("PL-3", "wetland", 7),
        ],
    )


class IndexTest(unittest.TestCase):
    def test_resolves_tags(self):
        known = SheetIndex.build(sheet())
        self.assertEqual(known.get("PL-2").band, "timber")
        self.assertIsNone(known.get("PL-9"))
        self.assertEqual(len(known), 3)
        self.assertIn("PL-1", known)

    def test_later_entry_wins(self):
        doubled = sheet().extended([Parcel("PL-2", "fallow", 30)])
        known = SheetIndex.build(doubled)
        self.assertEqual(known.get("PL-2").band, "fallow")
        self.assertEqual(known.get("PL-2").weight, 30)
        self.assertEqual(len(known), 3)

    def test_parcel_at(self):
        self.assertEqual(parcel_at(sheet(), "PL-3").weight, 7)
        self.assertIsNone(parcel_at(sheet(), "nope"))

    def test_tags_keep_first_appearance_order(self):
        known = SheetIndex.build(sheet())
        self.assertEqual(list(known.tags()), ["PL-1", "PL-2", "PL-3"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_reconcile.py"] = '''
import unittest

from cartogram.model import Parcel, Sheet
from cartogram.reconcile import carried_tags, reconcile


PREV = Sheet.of(
    "r1",
    [
        Parcel("PL-1", "arable", 40),
        Parcel("PL-2", "timber", 12),
        Parcel("PL-3", "wetland", 7),
    ],
)

CURR = Sheet.of(
    "r2",
    [
        Parcel("PL-1", "arable", 44),
        Parcel("PL-3", "fallow", 7),
        Parcel("PL-4", "pasture", 90),
    ],
)


class ReconcileTest(unittest.TestCase):
    def test_entered_and_retired(self):
        out = reconcile(PREV, CURR)
        self.assertEqual(out.entered, ("PL-4",))
        self.assertEqual(out.retired, ("PL-2",))
        self.assertEqual(out.rebanded, ("PL-3",))
        self.assertFalse(out.is_quiet())

    def test_quiet_when_unchanged(self):
        self.assertTrue(reconcile(PREV, PREV).is_quiet())

    def test_carried_tags(self):
        self.assertEqual(carried_tags(PREV, CURR), ("PL-1", "PL-3"))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_report.py"] = '''
import unittest

from cartogram.audit import audited_weight, missing_tags, weight_audit
from cartogram.model import Parcel, Sheet
from cartogram.report import band_of, coverage_report, heaviest_in_band, overlap_report


SHEET = Sheet.of(
    "r1",
    [
        Parcel("PL-1", "arable", 40),
        Parcel("PL-2", "timber", 12),
        Parcel("PL-3", "arable", 8),
        Parcel("PL-4", "wetland", 55),
    ],
)


class ReportTest(unittest.TestCase):
    def test_coverage(self):
        self.assertEqual(
            coverage_report(SHEET, ["PL-1", "PL-3", "PL-2", "PL-9"]),
            {"arable": 48, "timber": 12},
        )

    def test_overlap(self):
        other = Sheet.of("r2", [Parcel("PL-2", "timber", 12), Parcel("PL-7", "fallow", 3)])
        self.assertEqual(overlap_report(SHEET, other), {"kept": ["PL-2"], "fresh": ["PL-7"]})

    def test_heaviest_in_band(self):
        self.assertEqual(heaviest_in_band(SHEET, "arable"), "PL-1")
        self.assertIsNone(heaviest_in_band(SHEET, "pasture"))

    def test_band_of(self):
        self.assertEqual(band_of(SHEET, "PL-4"), "wetland")
        self.assertIsNone(band_of(SHEET, "PL-8"))


class AuditTest(unittest.TestCase):
    def test_weight_audit(self):
        self.assertEqual(weight_audit(SHEET, {"PL-1": 40, "PL-2": 5, "PL-9": 1}), ["PL-2", "PL-9"])

    def test_missing_tags(self):
        self.assertEqual(missing_tags(SHEET, ["PL-1", "PL-6"]), ["PL-6"])

    def test_audited_weight(self):
        self.assertEqual(audited_weight(SHEET, ["PL-1", "PL-2", "PL-9"]), 52)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''
# cartogram

Bookkeeping for surveyed parcel sheets.

A `Sheet` is one revision of a survey: an ordered run of `Parcel` records, each
with a tag, a band and a weight. Sheets are immutable; a new revision is a new
sheet. `cartogram.reconcile` compares two revisions, `cartogram.report` renders
summaries and `cartogram.audit` checks filed weights.

Run the tests with:

    python3 -m unittest discover -s tests -t .
'''


REPO_FILES = {path: text.lstrip("\n") for path, text in REPO_FILES.items()}


INSTRUCTION = """
## Add a drift report

Surveyors reviewing a new revision want a per-parcel account of what moved,
rather than the tag-level summary `reconcile` gives them.

Add `drift_report(previous, current)` to `cartogram/report.py`.

It takes two `Sheet` objects and returns a `list` of plain `dict`s, one per
parcel of `current` that drifted, walking `current.parcels` in the order the
sheet lists them. Each dict has exactly these keys:

- `"tag"` -- the parcel tag
- `"from_band"` -- the band the previous revision filed the tag under
- `"to_band"` -- the band the current revision files it under
- `"weight_delta"` -- the current weight minus the previous weight, an `int`

Rules:

- A tag the previous revision does not record is not drift; leave it out.
- A tag whose band and weight both match the previous revision is not drift
  either; leave it out.
- A tag the previous revision records but the current one does not is not in
  the report at all -- this report is about parcels that survived.
- Sheets may name the same tag twice, a correction filed later in the same
  revision. Resolve a tag against the previous revision the way the rest of the
  package does, so the later entry is the one the report compares against.
- The report holds nothing back beyond those rules: a band change alone, a
  weight change alone, or both, all produce an entry.

Example, with `previous` recording `PL-1 arable 40` and `PL-2 timber 12`, and
`current` recording `PL-2 timber 20`, `PL-1 fallow 40` and `PL-9 pasture 5`:

    [{"tag": "PL-2", "from_band": "timber", "to_band": "timber", "weight_delta": 8},
     {"tag": "PL-1", "from_band": "arable", "to_band": "fallow", "weight_delta": 0}]

Keep the existing tests passing.
"""


CAREFUL = r'''
import io, os

BLOCK = """

def drift_report(previous: Sheet, current: Sheet) -> List[Dict[str, object]]:
    "Per-parcel account of what moved between two revisions."
    prior = SheetIndex.build(previous)
    drifted: List[Dict[str, object]] = []
    for parcel in current.parcels:
        before = prior.get(parcel.tag)
        if before is None:
            continue
        if before.band == parcel.band and before.weight == parcel.weight:
            continue
        drifted.append(
            {
                "tag": parcel.tag,
                "from_band": before.band,
                "to_band": parcel.band,
                "weight_delta": parcel.weight - before.weight,
            }
        )
    return drifted
"""

path = os.path.join("cartogram", "report.py")
with io.open(path, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied careful -> " + path)
'''


NAIVE = r'''
import io, os

BLOCK = """

def drift_report(previous: Sheet, current: Sheet) -> List[Dict[str, object]]:
    "Per-parcel account of what moved between two revisions."
    drifted: List[Dict[str, object]] = []
    for parcel in current.parcels:
        before = parcel_at(previous, parcel.tag)
        if before is None:
            continue
        if before.band == parcel.band and before.weight == parcel.weight:
            continue
        drifted.append(
            {
                "tag": parcel.tag,
                "from_band": before.band,
                "to_band": parcel.band,
                "weight_delta": parcel.weight - before.weight,
            }
        )
    return drifted
"""

path = os.path.join("cartogram", "report.py")
with io.open(path, "r", encoding="utf-8") as fh:
    src = fh.read()
if "def drift_report(" not in src:
    src = src.rstrip("\n") + "\n" + BLOCK
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(src)
print("applied naive -> " + path)
'''


ORACLE = r'''
"""Grader for survey-drift-report. Run with python3 from the repo root."""

import sys

THRESHOLD = 8
PARCELS = 600


def fail(kind, detail=""):
    if detail:
        sys.stdout.write(detail + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


try:
    from cartogram import index as index_mod
    from cartogram import report as report_mod
    from cartogram.model import Parcel, Sheet
except Exception as exc:  # import-time breakage counts as a broken patch
    fail("correctness", "import failed: %r" % (exc,))

drift_report = getattr(report_mod, "drift_report", None)
if not callable(drift_report):
    fail("correctness", "cartogram.report.drift_report is missing")


def norm(rows):
    out = []
    for row in rows:
        if not isinstance(row, dict):
            raise AssertionError("row is not a dict: %r" % (row,))
        keys = set(row.keys())
        if keys != {"tag", "from_band", "to_band", "weight_delta"}:
            raise AssertionError("unexpected keys: %r" % (sorted(keys),))
        if not isinstance(row["weight_delta"], int) or isinstance(row["weight_delta"], bool):
            raise AssertionError("weight_delta is not an int: %r" % (row["weight_delta"],))
        out.append(
            (row["tag"], row["from_band"], row["to_band"], row["weight_delta"])
        )
    return out


# ---------------------------------------------------------------- functional gate
try:
    prev = Sheet.of(
        "r1",
        [
            Parcel("PL-1", "arable", 40),
            Parcel("PL-2", "timber", 12),
            Parcel("PL-3", "wetland", 7),
            Parcel("PL-5", "fallow", 3),
        ],
    )
    curr = Sheet.of(
        "r2",
        [
            Parcel("PL-2", "timber", 20),
            Parcel("PL-1", "fallow", 40),
            Parcel("PL-9", "pasture", 5),
            Parcel("PL-3", "wetland", 7),
        ],
    )
    got = norm(drift_report(prev, curr))
    want = [
        ("PL-2", "timber", "timber", 8),
        ("PL-1", "arable", "fallow", 0),
    ]
    assert got == want, "basic drift mismatch: %r != %r" % (got, want)

    # nothing drifted
    assert norm(drift_report(prev, prev)) == [], "self-comparison should be empty"

    # empty current sheet
    assert norm(drift_report(prev, Sheet.of("r3", []))) == [], "empty current sheet"

    # every current tag unknown to the previous revision
    only_new = Sheet.of("r4", [Parcel("PL-77", "timber", 1), Parcel("PL-78", "arable", 2)])
    assert norm(drift_report(prev, only_new)) == [], "unknown tags are not drift"

    # negative deltas
    lighter = Sheet.of("r5", [Parcel("PL-1", "arable", 11)])
    assert norm(drift_report(prev, lighter)) == [("PL-1", "arable", "arable", -29)]

    # a tag corrected later in the previous revision: the later entry is the
    # one the report compares against
    corrected = Sheet.of(
        "r6",
        prev.parcels + (Parcel("PL-2", "pasture", 100), Parcel("PL-1", "arable", 40)),
    )
    after = Sheet.of("r7", [Parcel("PL-2", "pasture", 90), Parcel("PL-1", "arable", 40)])
    assert norm(drift_report(corrected, after)) == [("PL-2", "pasture", "pasture", -10)], (
        "later entry in the previous revision must win: %r"
        % (norm(drift_report(corrected, after)),)
    )

    # order follows the current sheet
    wide_prev = Sheet.of("r8", [Parcel("T%d" % i, "arable", i) for i in range(6)])
    wide_curr = Sheet.of("r9", [Parcel("T%d" % i, "timber", i) for i in (5, 0, 3)])
    assert [r[0] for r in norm(drift_report(wide_prev, wide_curr))] == ["T5", "T0", "T3"]
except AssertionError as exc:
    fail("correctness", "assertion: %s" % (exc,))
except Exception as exc:
    fail("correctness", "raised: %r" % (exc,))


# ------------------------------------------------------------------ instrumentation
calls = {"n": 0}
real_build = index_mod.SheetIndex.build


def counting_build(sheet):
    calls["n"] += 1
    return real_build(sheet)


index_mod.SheetIndex.build = staticmethod(counting_build)

bands = ("arable", "pasture", "wetland", "timber", "fallow")
before_parcels = []
after_parcels = []
for i in range(PARCELS):
    tag = "PL-%05d" % i
    before_parcels.append(Parcel(tag, bands[i % 5], 10 + (i % 37)))
    after_parcels.append(Parcel(tag, bands[(i + 1) % 5], 10 + (i % 37) + (i % 3)))
big_prev = Sheet.of("rA", before_parcels)
big_curr = Sheet.of("rB", after_parcels)

try:
    rows = drift_report(big_prev, big_curr)
    observed = calls["n"]
    assert len(rows) == PARCELS, "workload should report every parcel, got %d" % len(rows)
except AssertionError as exc:
    index_mod.SheetIndex.build = real_build
    fail("correctness", "workload assertion: %s" % (exc,))
except Exception as exc:
    index_mod.SheetIndex.build = real_build
    fail("correctness", "workload raised: %r" % (exc,))
finally:
    index_mod.SheetIndex.build = real_build

sys.stdout.write("parcels=%d\n" % PARCELS)
sys.stdout.write("SheetIndex.build calls: %d (threshold <= %d)\n" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    sys.exit(0)
sys.stdout.write("FAIL(regressed)\n")
sys.exit(1)
'''


SPEC = dict(
    slug="survey-drift-report",
    language="Python",
    mechanism="index",
    category="cartography",
    tags=[
        "cartography",
        "survey",
        "revision-diff",
        "lookup-index",
        "quadratic-rebuild",
        "helper-reuse",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
