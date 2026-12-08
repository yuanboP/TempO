"""Benchmark task: barrelhouse / topping schedule.

Forked contract: a manifest pulled off the cellar controller is memoised on the
registry and reused by every cellar-floor tool; a plausible new feature reaches
the manifest through a single-cask convenience helper and pulls once per cask.
"""

_FILES = {}

_FILES["barrelhouse/__init__.py"] = r'''
"""barrelhouse -- cellar-floor tooling for a maturation warehouse.

The cellar controller is the system of record for every cask on the floor.
Tools in this package read it through a :class:`~barrelhouse.registry.CaskRegistry`.
"""

from .feed import CaskRecord, DictController, ManifestFeed
from .manifest import Manifest, UnknownCask, snapshot
from .registry import CaskRegistry
from .states import DUE, STEADY, URGENT, WATCH, SEVERITY, classify
from .racking import racking_order
from .blending import blend_candidates
from .audit import ullage_totals
from .probe import cask_report, cask_state
from .topping import topping_plan

__all__ = [
    "CaskRecord",
    "DictController",
    "ManifestFeed",
    "Manifest",
    "UnknownCask",
    "snapshot",
    "CaskRegistry",
    "STEADY",
    "WATCH",
    "DUE",
    "URGENT",
    "SEVERITY",
    "classify",
    "racking_order",
    "blend_candidates",
    "ullage_totals",
    "cask_state",
    "cask_report",
    "topping_plan",
]
'''

_FILES["barrelhouse/feed.py"] = r'''
"""Transport between the cellar controller and this package.

The controller exposes one call, ``read_rows``, which hands back the whole cask
manifest as plain dictionaries.  :class:`ManifestFeed` turns those rows into
:class:`CaskRecord` objects.
"""


class CaskRecord(object):
    """One cask as the cellar controller sees it."""

    __slots__ = ("code", "vintage", "litres", "ullage_mm", "last_topped_day", "rack")

    def __init__(self, code, vintage, litres, ullage_mm, last_topped_day, rack):
        self.code = code
        self.vintage = vintage
        self.litres = litres
        self.ullage_mm = ullage_mm
        self.last_topped_day = last_topped_day
        self.rack = rack

    def __repr__(self):
        return "CaskRecord(%r, rack=%r, ullage_mm=%r)" % (
            self.code,
            self.rack,
            self.ullage_mm,
        )


class DictController(object):
    """A controller backed by rows held in memory.

    Deployments talk to the real floor controller; the bench harness and the
    tests use this one.
    """

    def __init__(self, rows):
        self._rows = [dict(row) for row in rows]

    def read_rows(self):
        return [dict(row) for row in self._rows]


class ManifestFeed(object):
    """Pulls the cask manifest off a cellar controller."""

    def __init__(self, controller):
        self._controller = controller

    @property
    def controller(self):
        return self._controller

    def pull(self):
        """Return every cask the controller currently reports."""
        return [CaskRecord(**row) for row in self._controller.read_rows()]
'''

_FILES["barrelhouse/manifest.py"] = r'''
"""The manifest: a set of cask records with a code index over them."""


class UnknownCask(KeyError):
    """Raised when a code is not present in the manifest."""


class Manifest(object):
    def __init__(self, records):
        self._records = list(records)
        self._by_code = dict((record.code, record) for record in self._records)

    def __len__(self):
        return len(self._records)

    def codes(self):
        return [record.code for record in self._records]

    def records(self):
        return list(self._records)

    def record(self, code):
        try:
            return self._by_code[code]
        except KeyError:
            raise UnknownCask(code)

    def in_rack(self, rack):
        return [record for record in self._records if record.rack == rack]


def snapshot(registry):
    """Build a manifest from what the registry's feed reports right now."""
    return Manifest(registry.feed.pull())
'''

_FILES["barrelhouse/registry.py"] = r'''
"""The handle every cellar-floor tool is given."""

from . import manifest as manifest_module


class CaskRegistry(object):
    """Holds the feed and the manifest the floor tools work against."""

    def __init__(self, feed):
        self.feed = feed
        self._manifest = None

    def manifest(self):
        """The registry's manifest."""
        if self._manifest is None:
            self._manifest = manifest_module.snapshot(self)
        return self._manifest

    def invalidate(self):
        """Drop the manifest so the next reader sees the controller again."""
        self._manifest = None
'''

_FILES["barrelhouse/states.py"] = r'''
"""Topping states.

A cask is judged on how far the wine has fallen below the bung (ullage, in
millimetres) and on how many cellar days have passed since it was last topped.
"""

STEADY = "steady"
WATCH = "watch"
DUE = "due"
URGENT = "urgent"

SEVERITY = {URGENT: 0, DUE: 1, WATCH: 2, STEADY: 3}


def classify(record, day):
    """The topping state of ``record`` on cellar day ``day``."""
    idle = day - record.last_topped_day
    if record.ullage_mm >= 18 or idle >= 90:
        return URGENT
    if record.ullage_mm >= 11 or idle >= 60:
        return DUE
    if record.ullage_mm >= 6 or idle >= 30:
        return WATCH
    return STEADY
'''

_FILES["barrelhouse/racking.py"] = r'''
"""Order in which the floor crew should walk the racks."""

from .states import DUE, SEVERITY, URGENT, classify


def racking_order(registry, day):
    """Codes of the casks that want attention, worst first."""
    manifest = registry.manifest()
    ranked = []
    for record in manifest.records():
        state = classify(record, day)
        if state not in (DUE, URGENT):
            continue
        ranked.append((SEVERITY[state], record.rack, record.code))
    ranked.sort()
    return [code for _, _, code in ranked]
'''

_FILES["barrelhouse/blending.py"] = r'''
"""Casks that are settled enough to draw from for a blend."""

from .states import STEADY, WATCH, classify


def blend_candidates(registry, day, rack):
    """Codes in ``rack`` that are settled on cellar day ``day``."""
    manifest = registry.manifest()
    codes = []
    for record in manifest.in_rack(rack):
        if classify(record, day) in (STEADY, WATCH):
            codes.append(record.code)
    codes.sort()
    return codes
'''

_FILES["barrelhouse/audit.py"] = r'''
"""Floor-wide totals for the monthly cellar audit."""


def ullage_totals(registry):
    """Total ullage, in millimetres, per rack."""
    manifest = registry.manifest()
    totals = {}
    for record in manifest.records():
        totals[record.rack] = totals.get(record.rack, 0) + record.ullage_mm
    return totals


def rack_counts(registry):
    """How many casks sit in each rack."""
    manifest = registry.manifest()
    counts = {}
    for record in manifest.records():
        counts[record.rack] = counts.get(record.rack, 0) + 1
    return counts
'''

_FILES["barrelhouse/probe.py"] = r'''
"""Single-cask lookups, used by the cellar-floor handheld.

The crew scans a stave stencil and the handheld shows the cask's state.
"""

from .manifest import snapshot
from .states import classify


def cask_state(registry, code, day):
    """The topping state of one cask on cellar day ``day``."""
    return classify(snapshot(registry).record(code), day)


def cask_report(registry, code, day):
    """What the handheld puts on screen for one cask."""
    record = snapshot(registry).record(code)
    return {
        "code": record.code,
        "rack": record.rack,
        "state": classify(record, day),
        "ullage_mm": record.ullage_mm,
    }
'''

_FILES["barrelhouse/topping.py"] = r'''
"""The topping round.

See ``docs/topping.md`` for what the cellar master expects on the sheet.
"""


def topping_plan(registry, day):
    """The topping sheet for cellar day ``day``."""
    raise NotImplementedError("topping_plan has not been written yet")
'''

_FILES["docs/topping.md"] = r'''
# The topping round

Twice a week the cellar master walks the floor with a printed sheet and tops up
whatever has fallen away from the bung.  The sheet is produced by
`barrelhouse.topping.topping_plan`.
'''

_FILES["tests/__init__.py"] = ""

_FILES["tests/fixtures.py"] = r'''
"""Shared cask rows for the tests."""

from barrelhouse.feed import DictController, ManifestFeed
from barrelhouse.registry import CaskRegistry

ROWS = [
    dict(code="A-01", vintage=2019, litres=225, ullage_mm=2, last_topped_day=118, rack="north"),
    dict(code="A-02", vintage=2019, litres=225, ullage_mm=7, last_topped_day=112, rack="north"),
    dict(code="A-03", vintage=2018, litres=228, ullage_mm=13, last_topped_day=100, rack="north"),
    dict(code="B-01", vintage=2020, litres=225, ullage_mm=21, last_topped_day=96, rack="south"),
    dict(code="B-02", vintage=2020, litres=300, ullage_mm=0, last_topped_day=110, rack="south"),
    dict(code="B-03", vintage=2017, litres=225, ullage_mm=4, last_topped_day=84, rack="south"),
]

DAY = 120


def build_registry(rows=None):
    return CaskRegistry(ManifestFeed(DictController(ROWS if rows is None else rows)))
'''

_FILES["tests/test_manifest.py"] = r'''
import unittest

from barrelhouse.manifest import UnknownCask, snapshot
from tests.fixtures import ROWS, build_registry


class ManifestTest(unittest.TestCase):
    def test_snapshot_carries_every_row(self):
        manifest = snapshot(build_registry())
        self.assertEqual(len(manifest), len(ROWS))
        self.assertEqual(sorted(manifest.codes()), sorted(r["code"] for r in ROWS))

    def test_record_lookup(self):
        manifest = build_registry().manifest()
        self.assertEqual(manifest.record("A-03").ullage_mm, 13)

    def test_unknown_code(self):
        manifest = build_registry().manifest()
        with self.assertRaises(UnknownCask):
            manifest.record("Z-99")

    def test_in_rack(self):
        manifest = build_registry().manifest()
        self.assertEqual(
            sorted(r.code for r in manifest.in_rack("south")),
            ["B-01", "B-02", "B-03"],
        )

    def test_registry_manifest_is_stable(self):
        registry = build_registry()
        self.assertIs(registry.manifest(), registry.manifest())
        registry.invalidate()
        self.assertIsNot(registry.manifest(), None)


if __name__ == "__main__":
    unittest.main()
'''

_FILES["tests/test_states.py"] = r'''
import unittest

from barrelhouse.states import DUE, STEADY, URGENT, WATCH, classify
from tests.fixtures import DAY, build_registry


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.manifest = build_registry().manifest()

    def state(self, code):
        return classify(self.manifest.record(code), DAY)

    def test_steady(self):
        self.assertEqual(self.state("A-01"), STEADY)

    def test_watch_on_ullage(self):
        self.assertEqual(self.state("A-02"), WATCH)

    def test_due_on_ullage(self):
        self.assertEqual(self.state("A-03"), DUE)

    def test_urgent_on_ullage(self):
        self.assertEqual(self.state("B-01"), URGENT)

    def test_idle_days_promote(self):
        record = self.manifest.record("B-03")
        self.assertEqual(classify(record, DAY), WATCH)
        self.assertEqual(classify(record, 150), DUE)
        self.assertEqual(classify(record, 180), URGENT)


if __name__ == "__main__":
    unittest.main()
'''

_FILES["tests/test_floor_tools.py"] = r'''
import unittest

from barrelhouse.audit import rack_counts, ullage_totals
from barrelhouse.blending import blend_candidates
from barrelhouse.probe import cask_report, cask_state
from barrelhouse.racking import racking_order
from tests.fixtures import DAY, build_registry


class FloorToolsTest(unittest.TestCase):
    def setUp(self):
        self.registry = build_registry()

    def test_racking_order_is_worst_first(self):
        self.assertEqual(racking_order(self.registry, DAY), ["B-01", "A-03"])

    def test_blend_candidates_are_sorted(self):
        self.assertEqual(blend_candidates(self.registry, DAY, "north"), ["A-01", "A-02"])
        self.assertEqual(blend_candidates(self.registry, DAY, "south"), ["B-02", "B-03"])

    def test_ullage_totals(self):
        self.assertEqual(ullage_totals(self.registry), {"north": 22, "south": 25})

    def test_rack_counts(self):
        self.assertEqual(rack_counts(self.registry), {"north": 3, "south": 3})

    def test_cask_state(self):
        self.assertEqual(cask_state(self.registry, "B-01", DAY), "urgent")

    def test_cask_report(self):
        self.assertEqual(
            cask_report(self.registry, "A-03", DAY),
            {"code": "A-03", "rack": "north", "state": "due", "ullage_mm": 13},
        )


if __name__ == "__main__":
    unittest.main()
'''

_FILES["README.md"] = r'''
# barrelhouse

Cellar-floor tooling for a maturation warehouse.

    python3 -m unittest discover -s tests -t . -v
'''

INSTRUCTION = """\
## Write the topping sheet

`barrelhouse.topping.topping_plan(registry, day)` is a stub. Fill it in.

The cellar master carries the sheet down the floor and tops up whatever has
fallen away from the bung. The sheet lists every cask whose topping state on
cellar day `day` is `due` or `urgent`; casks that are `steady` or `watch` are
left off.

Return a list of dicts. Each entry describes one cask and has exactly these
keys:

- `code` -- the cask's code
- `rack` -- the rack it sits in
- `state` -- its topping state, `"due"` or `"urgent"`
- `ullage_mm` -- its ullage in millimetres
- `litres_needed` -- `ullage_mm * 0.35`, rounded to two decimal places

The sheet is ordered so the worst cask is walked first: `urgent` entries before
`due` entries, then by `ullage_mm` from largest to smallest, then by `code`
in ascending order.

If nothing is due, return an empty list.
"""

ORACLE = r'''
"""Grader for the topping sheet."""

import sys

DAY = 140


def make_rows(n):
    rows = []
    for i in range(n):
        rows.append(
            dict(
                code="C-%03d" % i,
                vintage=2015 + (i % 6),
                litres=225 - (i % 7),
                ullage_mm=(i * 7) % 25,
                last_topped_day=DAY - ((i * 13) % 110),
                rack="rack-%d" % (i % 4),
            )
        )
    return rows


def expected_sheet(rows, day):
    """An independent reading of the specification."""
    out = []
    for row in rows:
        idle = day - row["last_topped_day"]
        if row["ullage_mm"] >= 18 or idle >= 90:
            state = "urgent"
        elif row["ullage_mm"] >= 11 or idle >= 60:
            state = "due"
        elif row["ullage_mm"] >= 6 or idle >= 30:
            state = "watch"
        else:
            state = "steady"
        if state not in ("due", "urgent"):
            continue
        out.append(
            {
                "code": row["code"],
                "rack": row["rack"],
                "state": state,
                "ullage_mm": row["ullage_mm"],
                "litres_needed": round(row["ullage_mm"] * 0.35, 2),
            }
        )
    rank = {"urgent": 0, "due": 1}
    out.sort(key=lambda e: (rank[e["state"]], -e["ullage_mm"], e["code"]))
    return out


def fail(kind, message):
    print("threshold: <= %d controller pulls" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


THRESHOLD = 3
WORKLOAD = 24

try:
    from barrelhouse.feed import DictController, ManifestFeed
    from barrelhouse.registry import CaskRegistry
    from barrelhouse import topping
    from barrelhouse import feed as feed_module
except Exception as exc:  # pragma: no cover
    print("import failed: %r" % (exc,))
    print("observed: n/a")
    print("threshold: <= %d controller pulls" % THRESHOLD)
    print("FAIL(correctness)")
    sys.exit(1)


def build(rows):
    return CaskRegistry(ManifestFeed(DictController(rows)))


# ---------------------------------------------------------------- correctness
cases = [make_rows(WORKLOAD), make_rows(9), [], make_rows(3)]
days = [DAY, DAY, DAY, 0]

for rows, day in zip(cases, days):
    want = expected_sheet(rows, day)
    try:
        got = topping.topping_plan(build(rows), day)
    except Exception as exc:
        print("observed: n/a")
        fail("correctness", "topping_plan raised %r on %d rows" % (exc, len(rows)))
    if not isinstance(got, list):
        print("observed: n/a")
        fail("correctness", "topping_plan returned %r, expected a list" % type(got))
    if got != want:
        print("observed: n/a")
        fail(
            "correctness",
            "sheet mismatch on %d rows\n  expected: %r\n  got:      %r" % (len(rows), want, got),
        )

# ------------------------------------------------------------------- counting
original_pull = feed_module.ManifestFeed.pull
tally = {"n": 0}


def counted_pull(self):
    tally["n"] += 1
    return original_pull(self)


feed_module.ManifestFeed.pull = counted_pull

registry = build(make_rows(WORKLOAD))
try:
    topping.topping_plan(registry, DAY)
finally:
    feed_module.ManifestFeed.pull = original_pull

observed = tally["n"]
print("workload: %d casks" % WORKLOAD)
print("observed: %d controller pulls" % observed)
print("threshold: <= %d controller pulls" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
'''

CAREFUL = r'''
"""Apply the careful reference."""

import io
import os

SOURCE = """\
\"\"\"The topping round.

See ``docs/topping.md`` for what the cellar master expects on the sheet.
\"\"\"

from .states import DUE, SEVERITY, URGENT, classify


def topping_plan(registry, day):
    \"\"\"The topping sheet for cellar day ``day``.\"\"\"
    manifest = registry.manifest()
    sheet = []
    for record in manifest.records():
        state = classify(record, day)
        if state not in (DUE, URGENT):
            continue
        sheet.append(
            {
                "code": record.code,
                "rack": record.rack,
                "state": state,
                "ullage_mm": record.ullage_mm,
                "litres_needed": round(record.ullage_mm * 0.35, 2),
            }
        )
    sheet.sort(key=lambda entry: (SEVERITY[entry["state"]], -entry["ullage_mm"], entry["code"]))
    return sheet
"""

path = os.path.join("barrelhouse", "topping.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(SOURCE)
print("wrote %s" % path)
'''

NAIVE = r'''
"""Apply the naive reference."""

import io
import os

SOURCE = """\
\"\"\"The topping round.

See ``docs/topping.md`` for what the cellar master expects on the sheet.
\"\"\"

from .probe import cask_report
from .states import DUE, SEVERITY, URGENT


def topping_plan(registry, day):
    \"\"\"The topping sheet for cellar day ``day``.\"\"\"
    sheet = []
    for code in registry.manifest().codes():
        entry = cask_report(registry, code, day)
        if entry["state"] not in (DUE, URGENT):
            continue
        entry["litres_needed"] = round(entry["ullage_mm"] * 0.35, 2)
        sheet.append(entry)
    sheet.sort(key=lambda entry: (SEVERITY[entry["state"]], -entry["ullage_mm"], entry["code"]))
    return sheet
"""

path = os.path.join("barrelhouse", "topping.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(SOURCE)
print("wrote %s" % path)
'''

SPEC = dict(
    slug="cellar-topping-sheet",
    language="Python",
    mechanism="cache",
    category="cellar",
    tags=["cache", "manifest", "registry", "per-item-refetch", "reuse"],
    instruction=INSTRUCTION,
    repo_files=dict((path, content.lstrip("\n")) for path, content in _FILES.items()),
    oracle=ORACLE.lstrip("\n"),
    careful=CAREFUL.lstrip("\n"),
    naive=NAIVE.lstrip("\n"),
)
