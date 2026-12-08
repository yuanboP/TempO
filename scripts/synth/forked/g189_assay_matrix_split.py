"""Benchmark task: assay-matrix-split.

Forked contract (shape, not content, of pandas-dev/pandas #groupby factorisation):
a grouping object factorises its labels once and every consumer reads the cached
codes; a new feature that re-derives the label per record is correct but pays the
resolution cost N times instead of once per distinct descriptor.
"""

# --------------------------------------------------------------------------- #
# repository files (PRE-change)
# --------------------------------------------------------------------------- #

INIT_PY = '''"""Bench tooling for a wet-chemistry assay lab."""

from .records import Descriptor, Sample
from .taxonomy import MatrixTaxonomy, Rule, UNCLASSIFIED, default_taxonomy
from .keying import MatrixKeying
from .sheet import SampleSheet
from .batching import BatchPlan
from .intake import IntakeDesk, IntakeRejected
from .report import bench_summary

__all__ = [
    "Descriptor",
    "Sample",
    "MatrixTaxonomy",
    "Rule",
    "UNCLASSIFIED",
    "default_taxonomy",
    "MatrixKeying",
    "SampleSheet",
    "BatchPlan",
    "IntakeDesk",
    "IntakeRejected",
    "bench_summary",
]
'''

RECORDS_PY = '''"""Immutable bench records."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Descriptor:
    """How a sample arrived at the bench."""

    material: str
    prep: str
    dilution: int


@dataclass(frozen=True)
class Sample:
    """One vial on the rack."""

    sample_id: str
    descriptor: Descriptor
    volume_ml: float
'''

TAXONOMY_PY = '''"""Matrix taxonomy: descriptors in, canonical matrix keys out."""

from dataclasses import dataclass

UNCLASSIFIED = "matrix/unassigned"

MATERIAL_ALIASES = {
    "h2o": "potable",
    "potable": "drinking-water",
    "drinking-water": "water",
    "raw-water": "water",
    "sediment": "sludge",
    "sludge": "soil",
    "soil": "solid",
    "tailings": "solid",
    "plasma": "serum",
    "serum": "whole-blood",
    "whole-blood": "biofluid",
    "stack": "flue",
    "flue": "gas",
}

PREP_ALIASES = {
    "ad": "acid",
    "acid": "acid-digest",
    "sx": "solvent",
    "solvent": "solvent-extract",
    "neat": "none",
    "none": "direct",
    "as-received": "direct",
}


@dataclass(frozen=True)
class Rule:
    """One line of the matrix table. ``*`` matches anything."""

    material: str
    prep: str
    max_dilution: int
    key: str


def _canonical(token, aliases):
    """Walk the alias chain until the token settles."""
    token = token.strip().lower().replace("_", "-")
    seen = set()
    while token in aliases and token not in seen:
        seen.add(token)
        token = aliases[token]
    return token


class MatrixTaxonomy:
    """Ordered rule table mapping descriptors onto matrix keys."""

    def __init__(self, rules):
        self._rules = tuple(rules)

    @property
    def rules(self):
        return self._rules

    def resolve(self, descriptor):
        """Canonical matrix key for a single descriptor."""
        material = _canonical(descriptor.material, MATERIAL_ALIASES)
        prep = _canonical(descriptor.prep, PREP_ALIASES)
        for rule in self._rules:
            if rule.material != "*" and rule.material != material:
                continue
            if rule.prep != "*" and rule.prep != prep:
                continue
            if descriptor.dilution > rule.max_dilution:
                continue
            return rule.key
        return UNCLASSIFIED

    def resolve_many(self, descriptors):
        """Matrix keys for a run of descriptors, in the order given."""
        settled = {}
        out = []
        for descriptor in descriptors:
            key = settled.get(descriptor)
            if key is None:
                key = self.resolve(descriptor)
                settled[descriptor] = key
            out.append(key)
        return out


def default_taxonomy():
    """The table the bench ships with."""
    return MatrixTaxonomy(
        [
            Rule("water", "direct", 4, "matrix/aqueous-direct"),
            Rule("water", "acid-digest", 200, "matrix/aqueous-digest"),
            Rule("water", "solvent-extract", 50, "matrix/aqueous-extract"),
            Rule("solid", "acid-digest", 500, "matrix/solid-digest"),
            Rule("solid", "solvent-extract", 100, "matrix/solid-extract"),
            Rule("biofluid", "direct", 2, "matrix/biofluid-direct"),
            Rule("biofluid", "solvent-extract", 25, "matrix/biofluid-extract"),
            Rule("gas", "*", 10, "matrix/gas-loop"),
        ]
    )
'''

KEYING_PY = '''"""Factorised matrix labels for a fixed run of descriptors."""

from functools import cached_property


class MatrixKeying:
    """Codes and keys for one run of descriptors.

    ``keys`` holds each distinct matrix key in order of first appearance and
    ``codes`` holds, per descriptor, the offset of its key inside ``keys``.
    """

    def __init__(self, taxonomy, descriptors):
        self._taxonomy = taxonomy
        self._descriptors = tuple(descriptors)

    def __len__(self):
        return len(self._descriptors)

    @cached_property
    def _factorised(self):
        keys = []
        offsets = {}
        codes = []
        for label in self._taxonomy.resolve_many(self._descriptors):
            code = offsets.get(label)
            if code is None:
                code = len(keys)
                offsets[label] = code
                keys.append(label)
            codes.append(code)
        return tuple(keys), tuple(codes)

    @property
    def keys(self):
        return self._factorised[0]

    @property
    def codes(self):
        return self._factorised[1]

    def code_of(self, key):
        """Offset of ``key`` in ``keys``, or ``-1`` when it is absent."""
        try:
            return self.keys.index(key)
        except ValueError:
            return -1
'''

SHEET_PY = '''"""A rack of samples plus the taxonomy it is read against."""

from functools import cached_property

from .keying import MatrixKeying


class SampleSheet:
    """Records in rack order, together with their matrix keying."""

    def __init__(self, taxonomy, records):
        self.taxonomy = taxonomy
        self.records = tuple(records)

    def __len__(self):
        return len(self.records)

    @cached_property
    def keying(self):
        return MatrixKeying(self.taxonomy, [r.descriptor for r in self.records])

    def matrix_of(self, record):
        """Matrix key carried by one record."""
        return self.taxonomy.resolve(record.descriptor)

    def matrix_keys(self):
        """Distinct matrix keys, in order of first appearance."""
        return self.keying.keys

    def sample_ids(self):
        return [record.sample_id for record in self.records]

    def counts_by_matrix(self):
        """How many records sit under each matrix key."""
        keys = self.keying.keys
        tally = {key: 0 for key in keys}
        for code in self.keying.codes:
            tally[keys[code]] += 1
        return tally

    def volume_by_matrix(self):
        """Total vial volume under each matrix key."""
        keys = self.keying.keys
        totals = {key: 0.0 for key in keys}
        for code, record in zip(self.keying.codes, self.records):
            totals[keys[code]] += record.volume_ml
        return totals

    def heaviest_matrix(self):
        """Matrix key holding the most records, ties broken by first appearance."""
        counts = self.counts_by_matrix()
        best = None
        for key in self.keying.keys:
            if best is None or counts[key] > counts[best]:
                best = key
        return best
'''

BATCHING_PY = '''"""Turning a sheet into runnable instrument batches."""

from functools import cached_property


class BatchPlan:
    """Chunks a sheet into instrument batches, one matrix per batch."""

    def __init__(self, sheet, capacity=12):
        if capacity < 1:
            raise ValueError("capacity must be positive")
        self.sheet = sheet
        self.capacity = capacity

    @cached_property
    def batches(self):
        keying = self.sheet.keying
        keys = keying.keys
        pending = {key: [] for key in keys}
        for code, record in zip(keying.codes, self.sheet.records):
            pending[keys[code]].append(record.sample_id)
        planned = []
        for key in keys:
            ids = pending[key]
            for start in range(0, len(ids), self.capacity):
                planned.append((key, tuple(ids[start : start + self.capacity])))
        return tuple(planned)

    def batch_count(self):
        return len(self.batches)

    def runtime_slots(self):
        """One slot per batch, numbered from 1 in plan order."""
        return {slot: key for slot, (key, _ids) in enumerate(self.batches, start=1)}
'''

INTAKE_PY = '''"""The intake desk vets vials one at a time as they are booked in."""

from .taxonomy import UNCLASSIFIED


class IntakeRejected(Exception):
    """Raised when a vial cannot be placed on the matrix table."""


class IntakeDesk:
    """Books arriving vials against a sheet's taxonomy."""

    def __init__(self):
        self.log = []

    def accept(self, sheet, record):
        """Vet one arriving vial and note where it landed."""
        key = sheet.matrix_of(record)
        if key == UNCLASSIFIED:
            raise IntakeRejected("%s carries no known matrix" % record.sample_id)
        self.log.append((record.sample_id, key))
        return key

    def booked(self):
        return list(self.log)
'''

REPORT_PY = '''"""Plain-text bench paperwork."""


def bench_summary(sheet):
    """One line per matrix key: count and total volume."""
    counts = sheet.counts_by_matrix()
    volumes = sheet.volume_by_matrix()
    lines = []
    for key in sheet.matrix_keys():
        lines.append("%-26s %4d %9.1f mL" % (key, counts[key], volumes[key]))
    return "\\n".join(lines)


def plan_sheet(plan):
    """One line per batch in plan order."""
    lines = []
    for slot, (key, ids) in enumerate(plan.batches, start=1):
        lines.append("%02d %-26s %s" % (slot, key, ",".join(ids)))
    return "\\n".join(lines)
'''

FIXTURES_PY = '''"""Shared fixtures for the bench test-suite."""

from assaylab import Descriptor, Sample, default_taxonomy


DESCRIPTORS = [
    Descriptor("H2O", "as-received", 1),
    Descriptor("raw-water", "AD", 120),
    Descriptor("sediment", "acid", 300),
    Descriptor("plasma", "neat", 1),
    Descriptor("stack", "sx", 5),
    Descriptor("tailings", "solvent", 60),
    Descriptor("potable", "sx", 12),
    Descriptor("mystery-goo", "direct", 1),
]


def rack(count):
    """``count`` vials cycling through the eight bench descriptors."""
    out = []
    for i in range(count):
        descriptor = DESCRIPTORS[i % len(DESCRIPTORS)]
        out.append(Sample("S%04d" % i, descriptor, 1.0 + (i % 7)))
    return out


def bench_sheet(count=40):
    from assaylab import SampleSheet

    return SampleSheet(default_taxonomy(), rack(count))
'''

TEST_TAXONOMY_PY = '''import unittest

from assaylab import Descriptor, UNCLASSIFIED, default_taxonomy


class ResolveTests(unittest.TestCase):
    def setUp(self):
        self.taxonomy = default_taxonomy()

    def test_alias_chain_settles(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("H2O", "as-received", 1)),
            "matrix/aqueous-direct",
        )

    def test_dilution_bound_is_inclusive(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("water", "direct", 4)),
            "matrix/aqueous-direct",
        )
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("water", "direct", 5)),
            UNCLASSIFIED,
        )

    def test_wildcard_prep(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("stack", "sx", 5)),
            "matrix/gas-loop",
        )

    def test_unknown_material(self):
        self.assertEqual(
            self.taxonomy.resolve(Descriptor("mystery-goo", "direct", 1)),
            UNCLASSIFIED,
        )

    def test_resolve_many_matches_resolve(self):
        descriptors = [
            Descriptor("sediment", "acid", 300),
            Descriptor("plasma", "neat", 1),
            Descriptor("sediment", "acid", 300),
        ]
        self.assertEqual(
            self.taxonomy.resolve_many(descriptors),
            [self.taxonomy.resolve(d) for d in descriptors],
        )


if __name__ == "__main__":
    unittest.main()
'''

TEST_SHEET_PY = '''import unittest

from assaylab import SampleSheet, default_taxonomy

from tests.fixtures import bench_sheet, rack


class KeyingTests(unittest.TestCase):
    def test_codes_line_up_with_records(self):
        sheet = bench_sheet(24)
        self.assertEqual(len(sheet.keying.codes), 24)
        self.assertEqual(max(sheet.keying.codes), len(sheet.keying.keys) - 1)

    def test_keys_are_first_appearance_ordered(self):
        sheet = bench_sheet(16)
        first_seen = []
        for record in sheet.records:
            key = sheet.matrix_of(record)
            if key not in first_seen:
                first_seen.append(key)
        self.assertEqual(list(sheet.matrix_keys()), first_seen)

    def test_counts_add_up(self):
        sheet = bench_sheet(40)
        self.assertEqual(sum(sheet.counts_by_matrix().values()), 40)

    def test_volumes_add_up(self):
        sheet = bench_sheet(40)
        total = sum(r.volume_ml for r in sheet.records)
        self.assertAlmostEqual(sum(sheet.volume_by_matrix().values()), total)

    def test_heaviest_matrix(self):
        sheet = bench_sheet(40)
        counts = sheet.counts_by_matrix()
        self.assertEqual(counts[sheet.heaviest_matrix()], max(counts.values()))

    def test_empty_sheet(self):
        sheet = SampleSheet(default_taxonomy(), [])
        self.assertEqual(sheet.matrix_keys(), ())
        self.assertEqual(sheet.counts_by_matrix(), {})

    def test_code_of(self):
        sheet = SampleSheet(default_taxonomy(), rack(8))
        for offset, key in enumerate(sheet.matrix_keys()):
            self.assertEqual(sheet.keying.code_of(key), offset)
        self.assertEqual(sheet.keying.code_of("matrix/nope"), -1)


if __name__ == "__main__":
    unittest.main()
'''

TEST_BATCHING_PY = '''import unittest

from assaylab import BatchPlan, SampleSheet, default_taxonomy

from tests.fixtures import bench_sheet


class BatchPlanTests(unittest.TestCase):
    def test_every_sample_is_planned_once(self):
        sheet = bench_sheet(50)
        plan = BatchPlan(sheet, capacity=4)
        planned = [sid for _key, ids in plan.batches for sid in ids]
        self.assertEqual(sorted(planned), sorted(sheet.sample_ids()))

    def test_batches_do_not_mix_matrices(self):
        sheet = bench_sheet(50)
        plan = BatchPlan(sheet, capacity=4)
        by_id = {r.sample_id: sheet.matrix_of(r) for r in sheet.records}
        for key, ids in plan.batches:
            self.assertTrue(all(by_id[sid] == key for sid in ids))

    def test_capacity_is_respected(self):
        plan = BatchPlan(bench_sheet(50), capacity=3)
        self.assertTrue(all(len(ids) <= 3 for _key, ids in plan.batches))

    def test_slots_number_from_one(self):
        plan = BatchPlan(bench_sheet(20), capacity=5)
        self.assertEqual(sorted(plan.runtime_slots()), list(range(1, plan.batch_count() + 1)))

    def test_bad_capacity(self):
        with self.assertRaises(ValueError):
            BatchPlan(bench_sheet(4), capacity=0)

    def test_empty_plan(self):
        plan = BatchPlan(SampleSheet(default_taxonomy(), []))
        self.assertEqual(plan.batches, ())


if __name__ == "__main__":
    unittest.main()
'''

TEST_INTAKE_PY = '''import unittest

from assaylab import Descriptor, IntakeDesk, IntakeRejected, Sample, bench_summary

from tests.fixtures import bench_sheet


class IntakeTests(unittest.TestCase):
    def test_accepts_known_matrix(self):
        sheet = bench_sheet(8)
        desk = IntakeDesk()
        record = Sample("S9001", Descriptor("plasma", "neat", 1), 2.0)
        self.assertEqual(desk.accept(sheet, record), "matrix/biofluid-direct")
        self.assertEqual(desk.booked(), [("S9001", "matrix/biofluid-direct")])

    def test_rejects_unknown_matrix(self):
        sheet = bench_sheet(8)
        desk = IntakeDesk()
        record = Sample("S9002", Descriptor("mystery-goo", "direct", 1), 2.0)
        with self.assertRaises(IntakeRejected):
            desk.accept(sheet, record)
        self.assertEqual(desk.booked(), [])


class ReportTests(unittest.TestCase):
    def test_summary_has_one_line_per_matrix(self):
        sheet = bench_sheet(32)
        text = bench_summary(sheet)
        self.assertEqual(len(text.splitlines()), len(sheet.matrix_keys()))


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# assaylab

Bench tooling for a small wet-chemistry lab.

* `assaylab/taxonomy.py` — the matrix rule table
* `assaylab/keying.py` — factorised matrix labels for a run of descriptors
* `assaylab/sheet.py` — a rack of samples read against a taxonomy
* `assaylab/batching.py` — instrument batches
* `assaylab/intake.py` — the booking-in desk
* `assaylab/report.py` — paperwork

Run the suite from the repository root:

    python3 -m unittest discover -s tests -t .
'''

REPO_FILES = {
    "README.md": README_MD,
    "assaylab/__init__.py": INIT_PY,
    "assaylab/records.py": RECORDS_PY,
    "assaylab/taxonomy.py": TAXONOMY_PY,
    "assaylab/keying.py": KEYING_PY,
    "assaylab/sheet.py": SHEET_PY,
    "assaylab/batching.py": BATCHING_PY,
    "assaylab/intake.py": INTAKE_PY,
    "assaylab/report.py": REPORT_PY,
    "tests/__init__.py": "",
    "tests/fixtures.py": FIXTURES_PY,
    "tests/test_taxonomy.py": TEST_TAXONOMY_PY,
    "tests/test_sheet.py": TEST_SHEET_PY,
    "tests/test_batching.py": TEST_BATCHING_PY,
    "tests/test_intake.py": TEST_INTAKE_PY,
}

# --------------------------------------------------------------------------- #
# instruction
# --------------------------------------------------------------------------- #

INSTRUCTION = """## Split a sample sheet by matrix

The bench keeps asking which vials ended up under which matrix key, and today the
only way to get that is to re-walk the rack by hand.

Add a method `split_by_matrix(self)` to `SampleSheet` in `assaylab/sheet.py`.

It returns a `dict` mapping every matrix key present in the sheet to the list of
`sample_id` values of the records carrying that key.

Behaviour:

- A matrix key appears in the result if and only if at least one record in the
  sheet carries it.
- Keys are ordered by where their matrix is first seen walking the records in
  rack order.
- Each list is in rack order.
- Records that land on the unclassified key are grouped under it like any other
  key; they are not dropped.
- An empty sheet returns an empty dict.

For example, on a sheet whose records resolve to `A, B, A`, the result is
`{"A": ["S0", "S2"], "B": ["S1"]}`.
"""

# --------------------------------------------------------------------------- #
# reference implementations (self-applying scripts)
# --------------------------------------------------------------------------- #

_APPLY_TEMPLATE = '''import io
import os

PATH = os.path.join("assaylab", "sheet.py")

METHOD = {method!r}

with io.open(PATH, "r", encoding="utf-8") as fh:
    source = fh.read().rstrip("\\n")

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(source + "\\n" + METHOD)

print("patched " + PATH)
'''

_CAREFUL_METHOD = '''
    def split_by_matrix(self):
        """Sample ids under each matrix key, in rack order."""
        keying = self.keying
        keys = keying.keys
        split = {key: [] for key in keys}
        for code, record in zip(keying.codes, self.records):
            split[keys[code]].append(record.sample_id)
        return split
'''

_NAIVE_METHOD = '''
    def split_by_matrix(self):
        """Sample ids under each matrix key, in rack order."""
        split = {}
        for record in self.records:
            split.setdefault(self.matrix_of(record), []).append(record.sample_id)
        return split
'''

CAREFUL = _APPLY_TEMPLATE.format(method=_CAREFUL_METHOD)
NAIVE = _APPLY_TEMPLATE.format(method=_NAIVE_METHOD)

# --------------------------------------------------------------------------- #
# oracle
# --------------------------------------------------------------------------- #

ORACLE = r'''"""Grading oracle for assay-matrix-split. Run from the repository root."""

import os
import subprocess
import sys

WORKLOAD = 600
THRESHOLD = 24


def bail(tag, why):
    print(why)
    print(tag)
    raise SystemExit(0 if tag == "PASS(efficient)" else 1)


def main():
    root = os.path.abspath(os.path.dirname(os.path.abspath(__file__)))
    if not os.path.isdir(os.path.join(root, "assaylab")):
        root = os.getcwd()
    sys.path.insert(0, root)

    # ---- 1. the package's own suite must still pass ----------------------
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=root,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        bail("FAIL(correctness)", "existing suite failed:\n" + proc.stdout + proc.stderr)

    import assaylab
    import assaylab.taxonomy as taxonomy_mod
    from assaylab import Descriptor, Sample, SampleSheet, default_taxonomy

    if not hasattr(SampleSheet, "split_by_matrix"):
        bail("FAIL(correctness)", "SampleSheet.split_by_matrix is missing")

    DESCRIPTORS = [
        Descriptor("H2O", "as-received", 1),
        Descriptor("raw-water", "AD", 120),
        Descriptor("sediment", "acid", 300),
        Descriptor("plasma", "neat", 1),
        Descriptor("stack", "sx", 5),
        Descriptor("tailings", "solvent", 60),
        Descriptor("potable", "sx", 12),
        Descriptor("mystery-goo", "direct", 1),
    ]

    def rack(count, offset=0):
        return [
            Sample("S%04d" % i, DESCRIPTORS[(i + offset) % len(DESCRIPTORS)], 1.0 + (i % 7))
            for i in range(count)
        ]

    def expected(records, tax):
        out = {}
        for record in records:
            out.setdefault(tax.resolve(record.descriptor), []).append(record.sample_id)
        return out

    # ---- 2. functional gate ---------------------------------------------
    for size, offset in ((0, 0), (1, 3), (7, 5), (37, 0), (64, 2)):
        tax = default_taxonomy()
        records = rack(size, offset)
        sheet = SampleSheet(tax, records)
        got = sheet.split_by_matrix()
        want = expected(records, default_taxonomy())
        if not isinstance(got, dict):
            bail("FAIL(correctness)", "split_by_matrix returned %r, not a dict" % type(got))
        if list(got.keys()) != list(want.keys()):
            bail(
                "FAIL(correctness)",
                "size=%d key order %r != %r" % (size, list(got.keys()), list(want.keys())),
            )
        got_lists = {k: list(v) for k, v in got.items()}
        if got_lists != want:
            bail("FAIL(correctness)", "size=%d grouping %r != %r" % (size, got_lists, want))
        # must not disturb the sibling views
        if sum(sheet.counts_by_matrix().values()) != size:
            bail("FAIL(correctness)", "counts_by_matrix disturbed at size=%d" % size)

    # a sheet made only of unclassified vials
    odd = [Sample("X1", Descriptor("mystery-goo", "direct", 1), 1.0)]
    only = SampleSheet(default_taxonomy(), odd).split_by_matrix()
    if only != {"matrix/unassigned": ["X1"]}:
        bail("FAIL(correctness)", "unclassified vials mishandled: %r" % (only,))

    # ---- 3. count the event on the workload's FIRST use ------------------
    tax = default_taxonomy()
    sheet = SampleSheet(tax, rack(WORKLOAD))

    original = taxonomy_mod.MatrixTaxonomy.resolve
    calls = {"n": 0}

    def counted(self, descriptor):
        calls["n"] += 1
        return original(self, descriptor)

    taxonomy_mod.MatrixTaxonomy.resolve = counted
    try:
        result = sheet.split_by_matrix()
    finally:
        taxonomy_mod.MatrixTaxonomy.resolve = original

    if sum(len(v) for v in result.values()) != WORKLOAD:
        bail("FAIL(correctness)", "workload split lost records")

    observed = calls["n"]
    print("workload records      : %d" % WORKLOAD)
    print("distinct descriptors  : %d" % len(DESCRIPTORS))
    print("resolve() calls       : %d" % observed)
    print("threshold             : %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        raise SystemExit(0)
    print("FAIL(regressed)")
    raise SystemExit(1)


main()
'''

# --------------------------------------------------------------------------- #

SPEC = dict(
    slug="assay-matrix-split",
    language="Python",
    mechanism="index",
    category="assay",
    tags=[
        "grouping",
        "factorisation",
        "cached-property",
        "laboratory",
        "taxonomy",
        "sample-sheet",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
