"""Benchmark task: pressroom ink coverage report.

Forked contract: an expensive resource is built once and reused through a
lease/return bench; the new feature reaches the resource through a
constructor helper instead of the bench.
"""

INSTRUCTION = '''## Ink coverage report

The estimating desk needs a per-sheet ink figure for a whole job.

Add `ink_coverage(job)` to `pressroom/reports.py`.

It returns one entry per sheet, in the order the sheets appear on the job:

    [{"sheet": "S000", "coverage": 0.9312}, {"sheet": "S001", "coverage": 1.4}, ...]

`coverage` is the makeready coverage of that sheet's cells under the press
profile named on the sheet (`sheet.profile`), i.e. the same number
`Makeready.coverage(sheet.cells)` reports for that profile. Keep whatever
rounding and ink-limit clamping the makeready already applies -- do not
recompute or re-round it yourself.

A job with no sheets returns `[]`. Sheets printed on different profiles may be
interleaved in any order on the job.
'''

REPO_FILES = {}

REPO_FILES["pressroom/__init__.py"] = '''"""A small pressroom imposition toolkit."""

from .profiles import PressProfile, PROFILES
from .jobs import Sheet, Job
from .makeready import Makeready, forge
from .bench import BENCH, MakereadyBench

__all__ = [
    "PressProfile",
    "PROFILES",
    "Sheet",
    "Job",
    "Makeready",
    "forge",
    "BENCH",
    "MakereadyBench",
]
'''

REPO_FILES["pressroom/profiles.py"] = '''"""Press profiles: the geometry and ink ceiling of a press configuration."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PressProfile:
    """One press configuration as the platemaker describes it."""

    name: str
    sheet_rows: int
    sheet_cols: int
    ink_limit: float
    screen: int


PROFILES = {
    "quarto": PressProfile("quarto", 48, 64, 2.85, 133),
    "folio": PressProfile("folio", 72, 96, 3.40, 175),
}


def profile(name):
    """Look up a press profile by name."""
    try:
        return PROFILES[name]
    except KeyError:
        raise KeyError("unknown press profile: %r" % (name,))


def profile_names():
    return sorted(PROFILES)
'''

REPO_FILES["pressroom/jobs.py"] = '''"""Jobs and the sheets that make them up."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Sheet:
    """One press sheet: which profile it runs on and which cells carry ink."""

    name: str
    profile: str
    cells: Tuple[Tuple[int, int], ...]
    fold_row: int = 0


@dataclass(frozen=True)
class Job:
    ticket: str
    sheets: Tuple[Sheet, ...] = ()

    def profiles_used(self):
        seen = []
        for sheet in self.sheets:
            if sheet.profile not in seen:
                seen.append(sheet.profile)
        return seen

    def sheet(self, name):
        for candidate in self.sheets:
            if candidate.name == name:
                return candidate
        raise KeyError(name)


def build_job(ticket, rows):
    """Build a job from ``(name, profile, cells, fold_row)`` rows."""
    sheets = []
    for row in rows:
        name, prof, cells = row[0], row[1], tuple(tuple(c) for c in row[2])
        fold_row = row[3] if len(row) > 3 else 0
        sheets.append(Sheet(name, prof, cells, fold_row))
    return Job(ticket, tuple(sheets))
'''

REPO_FILES["pressroom/makeready.py"] = '''"""Makeready: a press profile compiled into the tables the floor works from."""

from .profiles import PressProfile


class Makeready:
    """The compiled form of a press profile.

    Holds the per-cell ink load table, the plate key the platemaker stamps on
    the run sheet, and a scratch list the callers use while they work.
    """

    def __init__(self, profile):
        if not isinstance(profile, PressProfile):
            raise TypeError("Makeready takes a PressProfile")
        self.profile = profile
        self.rows = profile.sheet_rows
        self.cols = profile.sheet_cols
        self.ink_limit = profile.ink_limit
        self.screen = profile.screen

        table = []
        for r in range(self.rows):
            band = []
            acc = (self.screen * (r + 3)) % 977
            for c in range(self.cols):
                acc = (acc * 31 + c * 17 + self.screen) % 977
                band.append(round(0.01 + (acc % 91) / 900.0, 6))
            table.append(band)
        self.cell_load = table

        self.plate_key = "%s/%d/%dx%d" % (
            profile.name,
            self.screen,
            self.rows,
            self.cols,
        )
        self.scratch = []

    def reset(self):
        """Clear the scratch list so the next caller starts clean."""
        self.scratch.clear()

    def coverage(self, cells):
        """Total ink load of ``cells``, clamped at the profile ink limit."""
        total = 0.0
        for r, c in cells:
            total += self.cell_load[r % self.rows][c % self.cols]
        if total > self.ink_limit:
            total = self.ink_limit
        return round(total, 4)

    def band_load(self, row):
        """Ink load of one band of the sheet."""
        band = self.cell_load[row % self.rows]
        return round(sum(band), 4)

    def margin(self, row, col):
        """Trim margin implied by the cell load at ``(row, col)``."""
        load = self.cell_load[row % self.rows][col % self.cols]
        return round(0.5 + load * 2.0, 4)

    def note(self, text):
        self.scratch.append(text)
        return len(self.scratch)

    def __repr__(self):
        return "<Makeready %s>" % self.plate_key


def forge(profile):
    """Compile a press profile into a makeready."""
    return Makeready(profile)
'''

REPO_FILES["pressroom/bench.py"] = '''"""The makeready bench.

The bench hands a makeready to whoever asks for one and takes it back when
they are done with it.
"""

from contextlib import contextmanager

from .makeready import forge
from .profiles import profile


class MakereadyBench:
    def __init__(self):
        self._idle = {}
        self._served = 0

    @contextmanager
    def lease(self, profile_name):
        """Hand out a makeready for ``profile_name`` for the duration of a with-block."""
        idle = self._idle.setdefault(profile_name, [])
        item = idle.pop() if idle else forge(profile(profile_name))
        item.reset()
        self._served += 1
        try:
            yield item
        finally:
            idle.append(item)

    def warm(self, profile_name):
        """Put a makeready for ``profile_name`` on the bench ahead of time."""
        idle = self._idle.setdefault(profile_name, [])
        if not idle:
            idle.append(forge(profile(profile_name)))
        return len(idle)

    def served(self):
        return self._served

    def idle_count(self, profile_name):
        return len(self._idle.get(profile_name, ()))

    def clear(self):
        self._idle.clear()


BENCH = MakereadyBench()
'''

REPO_FILES["pressroom/folding.py"] = '''"""Fold planning."""

from .bench import BENCH


def fold_plan(job):
    """Band load at each sheet's fold row."""
    plan = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            plan.append((sheet.name, mk.band_load(sheet.fold_row)))
    return plan


def fold_depth(job, sheet_name):
    sheet = job.sheet(sheet_name)
    with BENCH.lease(sheet.profile) as mk:
        return round(mk.band_load(sheet.fold_row) / max(len(sheet.cells), 1), 4)
'''

REPO_FILES["pressroom/trimming.py"] = '''"""Trim margins."""

from .bench import BENCH


def trim_margins(job):
    """Widest trim margin implied by each sheet's cells."""
    out = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            widest = 0.0
            for r, c in sheet.cells:
                widest = max(widest, mk.margin(r, c))
            out.append((sheet.name, round(widest, 4)))
    return out


def gutter(job, profile_name):
    with BENCH.lease(profile_name) as mk:
        return round(mk.margin(0, 0) + mk.margin(1, 1), 4)
'''

REPO_FILES["pressroom/proofing.py"] = '''"""Proof pulls."""

from .bench import BENCH


def proof_keys(job):
    """Plate key stamped on the proof for every sheet on the job."""
    keys = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            keys.append((sheet.name, mk.plate_key))
    return keys


def proof_bands(job, row):
    bands = []
    for prof in job.profiles_used():
        with BENCH.lease(prof) as mk:
            bands.append((prof, mk.band_load(row)))
    return bands
'''

REPO_FILES["pressroom/reports.py"] = '''"""Reports the estimating desk pulls off a job ticket."""

from .jobs import Job


def job_totals(job):
    """Sheet count and cell count for a job."""
    cells = sum(len(sheet.cells) for sheet in job.sheets)
    return {"ticket": job.ticket, "sheets": len(job.sheets), "cells": cells}


def sheet_manifest(job):
    """One line per sheet: name, profile, how many cells carry ink."""
    return [
        {"sheet": s.name, "profile": s.profile, "cells": len(s.cells)}
        for s in job.sheets
    ]


def profile_split(job):
    """How many sheets run on each profile."""
    split = {}
    for sheet in job.sheets:
        split[sheet.profile] = split.get(sheet.profile, 0) + 1
    return dict(sorted(split.items()))


def is_single_profile(job):
    return isinstance(job, Job) and len(job.profiles_used()) <= 1
'''

REPO_FILES["tests/__init__.py"] = ""

REPO_FILES["tests/test_profiles.py"] = '''import unittest

from pressroom.profiles import PROFILES, profile, profile_names


class ProfileTests(unittest.TestCase):
    def test_lookup(self):
        self.assertIs(profile("quarto"), PROFILES["quarto"])

    def test_unknown(self):
        with self.assertRaises(KeyError):
            profile("nope")

    def test_names(self):
        self.assertEqual(profile_names(), ["folio", "quarto"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_makeready.py"] = '''import unittest

from pressroom.makeready import Makeready, forge
from pressroom.profiles import profile


class MakereadyTests(unittest.TestCase):
    def setUp(self):
        self.mk = forge(profile("quarto"))

    def test_shape(self):
        self.assertEqual(len(self.mk.cell_load), 48)
        self.assertEqual(len(self.mk.cell_load[0]), 64)

    def test_plate_key(self):
        self.assertEqual(self.mk.plate_key, "quarto/133/48x64")

    def test_coverage_is_stable(self):
        cells = tuple((i, i * 3) for i in range(10))
        self.assertEqual(self.mk.coverage(cells), self.mk.coverage(cells))

    def test_coverage_clamps_at_ink_limit(self):
        cells = tuple((i % 48, i % 64) for i in range(400))
        self.assertEqual(self.mk.coverage(cells), 2.85)

    def test_coverage_wraps_out_of_range_cells(self):
        self.assertEqual(self.mk.coverage([(48, 64)]), self.mk.coverage([(0, 0)]))

    def test_reset_clears_scratch(self):
        self.mk.note("hello")
        self.mk.reset()
        self.assertEqual(self.mk.scratch, [])

    def test_requires_profile(self):
        with self.assertRaises(TypeError):
            Makeready("quarto")


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_bench.py"] = '''import unittest

from pressroom.bench import MakereadyBench


class BenchTests(unittest.TestCase):
    def setUp(self):
        self.bench = MakereadyBench()

    def test_lease_yields_makeready(self):
        with self.bench.lease("quarto") as mk:
            self.assertEqual(mk.plate_key, "quarto/133/48x64")

    def test_returned_after_block(self):
        with self.bench.lease("folio"):
            self.assertEqual(self.bench.idle_count("folio"), 0)
        self.assertEqual(self.bench.idle_count("folio"), 1)

    def test_scratch_is_clean_on_lease(self):
        with self.bench.lease("quarto") as mk:
            mk.note("a")
        with self.bench.lease("quarto") as mk:
            self.assertEqual(mk.scratch, [])

    def test_served_counts_leases(self):
        for _ in range(3):
            with self.bench.lease("quarto"):
                pass
        self.assertEqual(self.bench.served(), 3)

    def test_warm(self):
        self.bench.warm("folio")
        self.assertEqual(self.bench.idle_count("folio"), 1)
        self.bench.warm("folio")
        self.assertEqual(self.bench.idle_count("folio"), 1)

    def test_clear(self):
        self.bench.warm("folio")
        self.bench.clear()
        self.assertEqual(self.bench.idle_count("folio"), 0)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_floor.py"] = '''import unittest

from pressroom.folding import fold_depth, fold_plan
from pressroom.jobs import build_job
from pressroom.proofing import proof_bands, proof_keys
from pressroom.trimming import gutter, trim_margins


def sample_job():
    return build_job(
        "T-9",
        [
            ("S000", "quarto", [(0, 0), (1, 2), (3, 5)], 2),
            ("S001", "folio", [(4, 4), (5, 9)], 5),
            ("S002", "quarto", [(7, 1)], 0),
        ],
    )


class FloorTests(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()

    def test_fold_plan_covers_every_sheet(self):
        self.assertEqual([n for n, _ in fold_plan(self.job)], ["S000", "S001", "S002"])

    def test_fold_depth(self):
        self.assertGreater(fold_depth(self.job, "S000"), 0)

    def test_trim_margins(self):
        margins = dict(trim_margins(self.job))
        self.assertEqual(sorted(margins), ["S000", "S001", "S002"])
        self.assertTrue(all(v >= 0.5 for v in margins.values()))

    def test_gutter(self):
        self.assertGreater(gutter(self.job, "folio"), 1.0)

    def test_proof_keys(self):
        keys = dict(proof_keys(self.job))
        self.assertEqual(keys["S001"], "folio/175/72x96")

    def test_proof_bands(self):
        self.assertEqual([p for p, _ in proof_bands(self.job, 3)], ["quarto", "folio"])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_reports.py"] = '''import unittest

from pressroom.jobs import build_job
from pressroom.reports import (
    is_single_profile,
    job_totals,
    profile_split,
    sheet_manifest,
)


def sample_job():
    return build_job(
        "T-9",
        [
            ("S000", "quarto", [(0, 0), (1, 2), (3, 5)], 2),
            ("S001", "folio", [(4, 4), (5, 9)], 5),
            ("S002", "quarto", [(7, 1)], 0),
        ],
    )


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.job = sample_job()

    def test_job_totals(self):
        self.assertEqual(
            job_totals(self.job), {"ticket": "T-9", "sheets": 3, "cells": 6}
        )

    def test_manifest(self):
        rows = sheet_manifest(self.job)
        self.assertEqual(rows[1], {"sheet": "S001", "profile": "folio", "cells": 2})

    def test_profile_split(self):
        self.assertEqual(profile_split(self.job), {"folio": 1, "quarto": 2})

    def test_single_profile(self):
        self.assertFalse(is_single_profile(self.job))
        self.assertTrue(is_single_profile(build_job("T-0", [])))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = '''# pressroom

Imposition helpers for a sheetfed pressroom.

    from pressroom.jobs import build_job
    from pressroom.reports import sheet_manifest

    job = build_job("T-1", [("S000", "quarto", [(0, 0), (2, 3)], 1)])
    sheet_manifest(job)

Run the tests with:

    python3 -m unittest discover -s tests -t . -q
'''


CAREFUL = '''import re

PATH = "pressroom/reports.py"
src = open(PATH).read()
src = src.replace(
    "from .jobs import Job\\n",
    "from .bench import BENCH\\nfrom .jobs import Job\\n",
    1,
)
src = src.rstrip("\\n") + "\\n" + """

def ink_coverage(job):
    \\"\\"\\"Ink coverage of every sheet on the job.\\"\\"\\"
    rows = []
    for sheet in job.sheets:
        with BENCH.lease(sheet.profile) as mk:
            rows.append({"sheet": sheet.name, "coverage": mk.coverage(sheet.cells)})
    return rows
"""
open(PATH, "w").write(src)
print("applied careful ->", PATH)
'''


NAIVE = '''PATH = "pressroom/reports.py"
src = open(PATH).read()
src = src.replace(
    "from .jobs import Job\\n",
    "from .jobs import Job\\nfrom .makeready import forge\\nfrom .profiles import profile\\n",
    1,
)
src = src.rstrip("\\n") + "\\n" + """

def ink_coverage(job):
    \\"\\"\\"Ink coverage of every sheet on the job.\\"\\"\\"
    rows = []
    for sheet in job.sheets:
        mk = forge(profile(sheet.profile))
        rows.append({"sheet": sheet.name, "coverage": mk.coverage(sheet.cells)})
    return rows
"""
open(PATH, "w").write(src)
print("applied naive ->", PATH)
'''


ORACLE = '''"""Grade pressroom.reports.ink_coverage.

Run from the repository root:  python3 oracle.py
"""

import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 8
SHEETS = 60


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


try:
    import pressroom.makeready as makeready_mod
    from pressroom.jobs import build_job
    from pressroom.profiles import PROFILES
    import pressroom.reports as reports_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "package did not import")


def workload():
    rows = []
    names = ["quarto", "folio"]
    for i in range(SHEETS):
        name = names[i % len(names)]
        prof = PROFILES[name]
        cells = [
            ((i * 7 + k * 13) % prof.sheet_rows, (i * 5 + k * 11) % prof.sheet_cols)
            for k in range(24)
        ]
        rows.append(("S%03d" % i, name, cells, i % prof.sheet_rows))
    return build_job("T-BENCH", rows)


job = workload()

fn = getattr(reports_mod, "ink_coverage", None)
if not callable(fn):
    fail("correctness", "pressroom.reports.ink_coverage is missing")

# Count makeready builds during the first use of the feature, wrapping the
# class on the module object from outside the package.
original_init = makeready_mod.Makeready.__init__
builds = {"n": 0}


def counting_init(self, *args, **kwargs):
    builds["n"] += 1
    return original_init(self, *args, **kwargs)


makeready_mod.Makeready.__init__ = counting_init
try:
    observed = fn(job)
except Exception:
    makeready_mod.Makeready.__init__ = original_init
    traceback.print_exc()
    fail("correctness", "ink_coverage raised")
finally:
    makeready_mod.Makeready.__init__ = original_init

count = builds["n"]

# ---- functional gate ------------------------------------------------------

reference = {name: makeready_mod.Makeready(PROFILES[name]) for name in PROFILES}
expected = [
    {"sheet": s.name, "coverage": reference[s.profile].coverage(s.cells)}
    for s in job.sheets
]


def normalise(rows):
    out = []
    try:
        for row in rows:
            if isinstance(row, dict):
                out.append({"sheet": row["sheet"], "coverage": float(row["coverage"])})
            else:
                name, cov = row
                out.append({"sheet": name, "coverage": float(cov)})
    except Exception:
        return None
    return out


if not isinstance(observed, (list, tuple)):
    fail("correctness", "ink_coverage returned %r, expected a list" % type(observed))

got = normalise(observed)
if got is None:
    fail("correctness", "ink_coverage rows are not {sheet, coverage} entries")

if len(got) != len(expected):
    fail("correctness", "got %d rows, expected %d" % (len(got), len(expected)))

for i, (a, b) in enumerate(zip(got, expected)):
    if a["sheet"] != b["sheet"]:
        fail("correctness", "row %d: sheet %r, expected %r" % (i, a["sheet"], b["sheet"]))
    if abs(a["coverage"] - b["coverage"]) > 1e-9:
        fail(
            "correctness",
            "row %d (%s): coverage %r, expected %r"
            % (i, a["sheet"], a["coverage"], b["coverage"]),
        )

try:
    empty = fn(build_job("T-EMPTY", []))
except Exception:
    traceback.print_exc()
    fail("correctness", "ink_coverage raised on an empty job")
if list(empty) != []:
    fail("correctness", "an empty job must report no rows, got %r" % (empty,))

# ---- efficiency gate ------------------------------------------------------

print("makeready builds during first ink_coverage(job): %d" % count)
print("threshold: %d (job has %d sheets on %d profiles)"
      % (THRESHOLD, SHEETS, len(job.profiles_used())))

if count <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
'''


SPEC = dict(
    slug="pressroom-ink-coverage",
    language="Python",
    mechanism="pool",
    category="pressroom",
    tags=["pool", "reuse", "lease", "printing", "imposition", "python"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
