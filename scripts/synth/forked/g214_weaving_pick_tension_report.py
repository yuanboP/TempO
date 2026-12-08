"""Benchmark task: weaving / per-pick tension report.

Forked contract (from a Node.js stream regression where an internal buffer is
allocated once and reused, and a new per-chunk feature copies it every time):

  * an expensive artefact is compiled once per *draft* and memoised by a registry
  * every existing consumer loops over the run's *drafts* (a handful) and reaches
    the registry
  * the new feature loops over the run's *picks* (many), and the obvious
    implementation reaches ``draft.shed_plan()`` -- a one-line method that
    recompiles from scratch.
"""

# --------------------------------------------------------------------------
# repository files
# --------------------------------------------------------------------------

INIT_PY = '''"""loomworks -- drafting, sett planning and run reports for a jacquard shop."""

from .drafts import Draft, ShedPlan, compile_shed_plan, float_grade
from .registry import DraftRegistry
from .runs import Pick, Run
from .samples import sample_drafts, sample_run

__all__ = [
    "Draft",
    "ShedPlan",
    "compile_shed_plan",
    "float_grade",
    "DraftRegistry",
    "Pick",
    "Run",
    "sample_drafts",
    "sample_run",
]
'''

DRAFTS_PY = '''"""Drafts and the shed plans compiled from them.

A draft is the weaver's notation for a cloth: which shaft every warp end is
threaded through, which shafts each treadle lifts, and the order the treadles
are pressed in.  Compiling a draft walks every treadling step across every warp
end and records the shed -- which ends stand up when that treadle is pressed.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class ShedPlan:
    """The compiled sheds of a draft, one row per treadling step."""

    draft_id: str
    raised: Tuple[Tuple[bool, ...], ...]
    lift_counts: Tuple[int, ...]
    floats: Tuple[int, ...]

    def step_count(self):
        return len(self.raised)

    def shed(self, step):
        return self.raised[step]


@dataclass(frozen=True)
class Draft:
    """A threading, a tie-up and a treadling order."""

    draft_id: str
    name: str
    shafts: int
    threading: Tuple[int, ...]
    tieup: Tuple[frozenset, ...]
    treadling: Tuple[int, ...]

    def shed_plan(self):
        return compile_shed_plan(self)

    def end_count(self):
        return len(self.threading)


def compile_shed_plan(draft):
    """Walk the draft and record the shed for every treadling step."""
    rows = []
    lifts = []
    floats = []
    threading = draft.threading
    for treadle in draft.treadling:
        lifted = draft.tieup[treadle]
        row = []
        count = 0
        longest = 0
        current = 0
        for shaft in threading:
            up = shaft in lifted
            row.append(up)
            if up:
                count += 1
                current += 1
                if current > longest:
                    longest = current
            else:
                current = 0
        rows.append(tuple(row))
        lifts.append(count)
        floats.append(longest)
    return ShedPlan(draft.draft_id, tuple(rows), tuple(lifts), tuple(floats))


def float_grade(longest_float):
    """Grade the longest weft float a draft produces."""
    if longest_float <= 3:
        return "firm"
    if longest_float <= 7:
        return "supple"
    if longest_float <= 15:
        return "slack"
    return "unstable"
'''

REGISTRY_PY = '''"""The shop's draft registry."""


class UnknownDraft(KeyError):
    pass


class DraftRegistry:
    """Holds the drafts a run may reference, and the sheds compiled from them."""

    def __init__(self, drafts=()):
        self._drafts = {}
        self._plans = {}
        for draft in drafts:
            self.add(draft)

    def add(self, draft):
        self._drafts[draft.draft_id] = draft
        self._plans.pop(draft.draft_id, None)
        return draft

    def draft(self, draft_id):
        try:
            return self._drafts[draft_id]
        except KeyError:
            raise UnknownDraft(draft_id)

    def draft_ids(self):
        return list(self._drafts)

    def plan_for(self, draft_id):
        plan = self._plans.get(draft_id)
        if plan is None:
            plan = self.draft(draft_id).shed_plan()
            self._plans[draft_id] = plan
        return plan

    def __contains__(self, draft_id):
        return draft_id in self._drafts

    def __len__(self):
        return len(self._drafts)
'''

RUNS_PY = '''"""Runs: an ordered sequence of picks the loom will beat."""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Pick:
    """One beat of the weft."""

    index: int
    draft_id: str
    step: int
    shuttle: str = "A"


@dataclass
class Run:
    run_id: str
    picks: List[Pick] = field(default_factory=list)
    base_tension: float = 12.5

    def draft_ids(self):
        """The drafts this run touches, first-seen order."""
        seen = []
        for pick in self.picks:
            if pick.draft_id not in seen:
                seen.append(pick.draft_id)
        return seen

    def picks_for(self, draft_id):
        return [p for p in self.picks if p.draft_id == draft_id]

    def __len__(self):
        return len(self.picks)
'''

SAMPLES_PY = '''"""Sample drafts and runs used by the tests and the shop floor tooling."""

import random

from .drafts import Draft
from .runs import Pick, Run

DRAFT_SPECS = (
    ("dr-twill", "Broken twill", 8, 320, 16),
    ("dr-satin", "Warp satin", 8, 320, 16),
    ("dr-huck", "Huck lace", 8, 320, 16),
    ("dr-crepe", "Crepe ground", 8, 320, 16),
)


def _build(draft_id, name, shafts, ends, steps, seed):
    rng = random.Random(seed)
    threading = tuple((i + rng.randrange(shafts)) % shafts for i in range(ends))
    tieup = tuple(
        frozenset(s for s in range(shafts) if rng.random() < 0.45 or s == t % shafts)
        for t in range(shafts)
    )
    treadling = tuple(rng.randrange(shafts) for _ in range(steps))
    return Draft(draft_id, name, shafts, threading, tieup, treadling)


def sample_drafts():
    return [
        _build(did, name, shafts, ends, steps, 1000 + i)
        for i, (did, name, shafts, ends, steps) in enumerate(DRAFT_SPECS)
    ]


def sample_run(picks=64, run_id="run-0001", base_tension=12.5):
    drafts = sample_drafts()
    rng = random.Random(7)
    rows = []
    for i in range(picks):
        draft = drafts[i % len(drafts)]
        rows.append(
            Pick(
                index=i,
                draft_id=draft.draft_id,
                step=rng.randrange(len(draft.treadling)),
                shuttle="AB"[i % 2],
            )
        )
    return Run(run_id, rows, base_tension)
'''

SCHEDULER_PY = '''"""Beat scheduling for a run."""

from .drafts import float_grade


def beat_order(run, registry):
    """(pick index, lifted ends) for every pick, in pick order."""
    beats = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        for pick in run.picks_for(draft_id):
            beats.append((pick.index, plan.lift_counts[pick.step]))
    beats.sort()
    return beats


def shuttle_changes(run):
    changes = 0
    previous = None
    for pick in run.picks:
        if previous is not None and pick.shuttle != previous:
            changes += 1
        previous = pick.shuttle
    return changes


def run_grade(run, registry):
    worst = 0
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        for pick in run.picks_for(draft_id):
            if plan.floats[pick.step] > worst:
                worst = plan.floats[pick.step]
    return float_grade(worst)
'''

WARPING_PY = '''"""Warp beam and reed arithmetic."""


def sett_check(run, registry, reed_dents=10):
    """Ends-per-dent and peak lift for every draft the run touches."""
    rows = []
    for draft_id in run.draft_ids():
        draft = registry.draft(draft_id)
        plan = registry.plan_for(draft_id)
        ends = draft.end_count()
        rows.append(
            {
                "draft_id": draft_id,
                "ends": ends,
                "ends_per_dent": round(ends / reed_dents, 3),
                "peak_lift": max(plan.lift_counts),
            }
        )
    return rows


def beam_load(run, registry):
    """Total lifted ends across the run, per draft."""
    rows = []
    for draft_id in run.draft_ids():
        draft = registry.draft(draft_id)
        plan = registry.plan_for(draft_id)
        total = sum(plan.lift_counts[p.step] for p in run.picks_for(draft_id))
        rows.append({"draft_id": draft_id, "shafts": draft.shafts, "lifted": total})
    return rows
'''

PREVIEW_PY = '''"""Ascii preview of a single draft, for the drafting bench."""


def draft_preview(draft, steps=4, width=48):
    plan = draft.shed_plan()
    rows = []
    for i in range(min(steps, plan.step_count())):
        shed = plan.shed(i)[:width]
        rows.append("".join("#" if up else "." for up in shed))
    return rows
'''

REPORTS_PY = '''"""Reports over planned runs."""

from .drafts import float_grade


def run_summary(run, registry):
    rows = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        picks = run.picks_for(draft_id)
        rows.append(
            {
                "draft_id": draft_id,
                "picks": len(picks),
                "steps_used": sorted({p.step for p in picks}),
                "worst_float": max(plan.floats[p.step] for p in picks),
            }
        )
    return rows


def shaft_load_report(run, registry):
    rows = []
    for draft_id in run.draft_ids():
        plan = registry.plan_for(draft_id)
        picks = run.picks_for(draft_id)
        rows.append(
            {
                "draft_id": draft_id,
                "lifted_ends": sum(plan.lift_counts[p.step] for p in picks),
                "grade": float_grade(max(plan.floats[p.step] for p in picks)),
            }
        )
    return rows
'''

TEST_DRAFTS_PY = '''import unittest

from loomworks.drafts import Draft, compile_shed_plan, float_grade


def tiny():
    return Draft(
        draft_id="t",
        name="tiny",
        shafts=2,
        threading=(0, 1, 0, 1, 1, 1),
        tieup=(frozenset({0}), frozenset({1}), frozenset({0, 1})),
        treadling=(0, 1, 2),
    )


class TestDrafts(unittest.TestCase):
    def test_shed_rows(self):
        plan = compile_shed_plan(tiny())
        self.assertEqual(plan.shed(0), (True, False, True, False, False, False))
        self.assertEqual(plan.shed(1), (False, True, False, True, True, True))
        self.assertEqual(plan.shed(2), (True,) * 6)

    def test_lift_counts_and_floats(self):
        plan = compile_shed_plan(tiny())
        self.assertEqual(plan.lift_counts, (2, 4, 6))
        self.assertEqual(plan.floats, (1, 3, 6))

    def test_method_matches_function(self):
        draft = tiny()
        self.assertEqual(draft.shed_plan(), compile_shed_plan(draft))
        self.assertEqual(draft.end_count(), 6)

    def test_float_grade(self):
        self.assertEqual(float_grade(1), "firm")
        self.assertEqual(float_grade(7), "supple")
        self.assertEqual(float_grade(12), "slack")
        self.assertEqual(float_grade(40), "unstable")


if __name__ == "__main__":
    unittest.main()
'''

TEST_REGISTRY_PY = '''import unittest

from loomworks.registry import DraftRegistry, UnknownDraft
from loomworks.samples import sample_drafts


class TestRegistry(unittest.TestCase):
    def setUp(self):
        self.registry = DraftRegistry(sample_drafts())

    def test_lookup(self):
        self.assertEqual(len(self.registry), 4)
        self.assertIn("dr-huck", self.registry)
        self.assertEqual(self.registry.draft("dr-huck").name, "Huck lace")

    def test_unknown(self):
        with self.assertRaises(UnknownDraft):
            self.registry.draft("dr-nope")

    def test_plan_matches_draft(self):
        plan = self.registry.plan_for("dr-twill")
        self.assertEqual(plan, self.registry.draft("dr-twill").shed_plan())
        self.assertEqual(plan.step_count(), 16)

    def test_readding_replaces(self):
        drafts = sample_drafts()
        self.registry.add(drafts[0])
        self.assertEqual(len(self.registry), 4)


if __name__ == "__main__":
    unittest.main()
'''

TEST_REPORTS_PY = '''import unittest

from loomworks.registry import DraftRegistry
from loomworks.reports import run_summary, shaft_load_report
from loomworks.samples import sample_drafts, sample_run


class TestReports(unittest.TestCase):
    def setUp(self):
        self.registry = DraftRegistry(sample_drafts())
        self.run = sample_run(64)

    def test_run_summary_shape(self):
        rows = run_summary(self.run, self.registry)
        self.assertEqual([r["draft_id"] for r in rows], self.run.draft_ids())
        self.assertEqual(sum(r["picks"] for r in rows), 64)
        for row in rows:
            self.assertTrue(row["steps_used"])
            self.assertGreaterEqual(row["worst_float"], 1)

    def test_shaft_load_report(self):
        rows = shaft_load_report(self.run, self.registry)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertGreater(row["lifted_ends"], 0)
            self.assertIn(row["grade"], {"firm", "supple", "slack", "unstable"})


if __name__ == "__main__":
    unittest.main()
'''

TEST_FLOOR_PY = '''import unittest

from loomworks.preview import draft_preview
from loomworks.registry import DraftRegistry
from loomworks.samples import sample_drafts, sample_run
from loomworks.scheduler import beat_order, run_grade, shuttle_changes
from loomworks.warping import beam_load, sett_check


class TestFloor(unittest.TestCase):
    def setUp(self):
        self.drafts = sample_drafts()
        self.registry = DraftRegistry(self.drafts)
        self.run = sample_run(64)

    def test_beat_order(self):
        beats = beat_order(self.run, self.registry)
        self.assertEqual([i for i, _ in beats], list(range(64)))

    def test_shuttle_changes(self):
        self.assertEqual(shuttle_changes(self.run), 63)

    def test_run_grade(self):
        self.assertIn(run_grade(self.run, self.registry),
                      {"firm", "supple", "slack", "unstable"})

    def test_sett_check(self):
        rows = sett_check(self.run, self.registry, reed_dents=10)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["ends"], 320)
            self.assertEqual(row["ends_per_dent"], 32.0)

    def test_beam_load(self):
        rows = beam_load(self.run, self.registry)
        self.assertEqual(len(rows), 4)
        for row in rows:
            self.assertEqual(row["shafts"], 8)

    def test_preview(self):
        rows = draft_preview(self.drafts[0], steps=3, width=20)
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(len(row), 20)
            self.assertTrue(set(row) <= {"#", "."})


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# loomworks

Drafting, sett planning and run reports for an eight-shaft jacquard shop.

    python3 -m unittest discover -s tests -t . -v

Layout:

* `loomworks/drafts.py`    -- drafts and the shed plans compiled from them
* `loomworks/registry.py`  -- the shop's draft registry
* `loomworks/runs.py`      -- runs and picks
* `loomworks/samples.py`   -- sample drafts and runs
* `loomworks/scheduler.py` -- beat ordering
* `loomworks/warping.py`   -- reed and beam arithmetic
* `loomworks/preview.py`   -- ascii preview of a single draft
* `loomworks/reports.py`   -- run reports
'''

REPO_FILES = {
    "README.md": README_MD,
    "loomworks/__init__.py": INIT_PY,
    "loomworks/drafts.py": DRAFTS_PY,
    "loomworks/registry.py": REGISTRY_PY,
    "loomworks/runs.py": RUNS_PY,
    "loomworks/samples.py": SAMPLES_PY,
    "loomworks/scheduler.py": SCHEDULER_PY,
    "loomworks/warping.py": WARPING_PY,
    "loomworks/preview.py": PREVIEW_PY,
    "loomworks/reports.py": REPORTS_PY,
    "tests/__init__.py": "",
    "tests/test_drafts.py": TEST_DRAFTS_PY,
    "tests/test_registry.py": TEST_REGISTRY_PY,
    "tests/test_reports.py": TEST_REPORTS_PY,
    "tests/test_floor.py": TEST_FLOOR_PY,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Per-pick tension report

`loomworks/reports.py` already carries `run_summary` and `shaft_load_report`,
which both report one row per draft. The floor supervisor wants the same
information broken out per pick, so she can see where the beam is loaded
hardest during a run.

Add a third function to `loomworks/reports.py`:

```python
pick_tension_report(run, registry) -> list[dict]
```

It returns one dict per pick in `run.picks`, in pick order. Each dict has
exactly these keys:

* `pick` — the pick's `index`
* `draft_id` — the draft that pick weaves
* `step` — the pick's treadling `step`
* `raised` — how many warp ends stand up in that step's shed
* `max_float` — the longest unbroken stretch of raised ends in that step's shed
* `tension` — `round(run.base_tension * (1 + raised / ends), 4)`, where `ends`
  is the number of warp ends in that pick's draft

A run mixes several drafts, and different picks of the same draft may use
different treadling steps. Every draft a run references is in the registry.

Leave the existing functions and the existing tests alone.
'''

# --------------------------------------------------------------------------
# references
# --------------------------------------------------------------------------

CAREFUL = r'''#!/usr/bin/env python3
"""Careful reference: resolve each draft's shed plan through the registry."""

import io

ADDITION = """

def pick_tension_report(run, registry):
    rows = []
    for pick in run.picks:
        draft = registry.draft(pick.draft_id)
        plan = registry.plan_for(pick.draft_id)
        raised = plan.lift_counts[pick.step]
        ends = draft.end_count()
        rows.append(
            {
                "pick": pick.index,
                "draft_id": pick.draft_id,
                "step": pick.step,
                "raised": raised,
                "max_float": plan.floats[pick.step],
                "tension": round(run.base_tension * (1 + raised / ends), 4),
            }
        )
    return rows
"""

path = "loomworks/reports.py"
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def pick_tension_report" in source:
    raise SystemExit("pick_tension_report already present")
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n" + ADDITION)
print("patched", path)
'''

NAIVE = r'''#!/usr/bin/env python3
"""Naive reference: compile the pick's draft where the pick is handled."""

import io

ADDITION = """

def pick_tension_report(run, registry):
    rows = []
    for pick in run.picks:
        draft = registry.draft(pick.draft_id)
        plan = draft.shed_plan()
        raised = plan.lift_counts[pick.step]
        ends = draft.end_count()
        rows.append(
            {
                "pick": pick.index,
                "draft_id": pick.draft_id,
                "step": pick.step,
                "raised": raised,
                "max_float": plan.floats[pick.step],
                "tension": round(run.base_tension * (1 + raised / ends), 4),
            }
        )
    return rows
"""

path = "loomworks/reports.py"
with io.open(path, "r", encoding="utf-8") as fh:
    source = fh.read()
if "def pick_tension_report" in source:
    raise SystemExit("pick_tension_report already present")
with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(source.rstrip("\n") + "\n" + ADDITION)
print("patched", path)
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = r'''#!/usr/bin/env python3
"""Oracle for pick-tension-report.

Run from the repository root:  python3 oracle.py
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

LIMIT = 10
PICKS = 64

KEYS = ("pick", "draft_id", "step", "raised", "max_float", "tension")


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    from loomworks import drafts as drafts_mod
    from loomworks.registry import DraftRegistry
    from loomworks.samples import sample_drafts, sample_run
    from loomworks import reports as reports_mod
except Exception:
    traceback.print_exc()
    fail("correctness", "import of loomworks failed")

fn = getattr(reports_mod, "pick_tension_report", None)
if not callable(fn):
    fail("correctness", "loomworks.reports.pick_tension_report is missing")


def expected_rows(run, by_id):
    out = []
    for pick in run.picks:
        draft = by_id[pick.draft_id]
        lifted = draft.tieup[draft.treadling[pick.step]]
        raised = 0
        longest = 0
        current = 0
        for shaft in draft.threading:
            if shaft in lifted:
                raised += 1
                current += 1
                if current > longest:
                    longest = current
            else:
                current = 0
        ends = len(draft.threading)
        out.append(
            {
                "pick": pick.index,
                "draft_id": pick.draft_id,
                "step": pick.step,
                "raised": raised,
                "max_float": longest,
                "tension": round(run.base_tension * (1 + raised / ends), 4),
            }
        )
    return out


# ---------------------------------------------------------------- functional
def build():
    ds = sample_drafts()
    return sample_run(PICKS), DraftRegistry(ds), {d.draft_id: d for d in ds}


run, registry, by_id = build()
want = expected_rows(run, by_id)

try:
    got = fn(run, registry)
except Exception:
    traceback.print_exc()
    fail("correctness", "pick_tension_report raised")

if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))

for i, (a, b) in enumerate(zip(got, want)):
    if not isinstance(a, dict):
        fail("correctness", "row %d is not a dict" % i)
    if set(a) != set(KEYS):
        fail("correctness", "row %d keys %r != %r" % (i, sorted(a), sorted(KEYS)))
    for key in KEYS:
        if key == "tension":
            if abs(float(a[key]) - b[key]) > 1e-9:
                fail("correctness", "row %d tension %r != %r" % (i, a[key], b[key]))
        elif a[key] != b[key]:
            fail("correctness", "row %d %s %r != %r" % (i, key, a[key], b[key]))

# a second run with a different pick count, to catch hard-coded output
run2, registry2, by_id2 = build()
run2.picks = run2.picks[:23]
run2.base_tension = 9.75
try:
    got2 = fn(run2, registry2)
except Exception:
    traceback.print_exc()
    fail("correctness", "pick_tension_report raised on the short run")
if got2 != expected_rows(run2, by_id2):
    fail("correctness", "short-run rows do not match")

# ------------------------------------------------------------------- counting
calls = {"n": 0}
original = drafts_mod.compile_shed_plan


def counting(draft):
    calls["n"] += 1
    return original(draft)


run3, registry3, _ = build()
drafts_mod.compile_shed_plan = counting
try:
    fn(run3, registry3)
finally:
    drafts_mod.compile_shed_plan = original

observed = calls["n"]
print("shed plan compiles on first report: %d (threshold %d, picks %d)"
      % (observed, LIMIT, PICKS))

if observed <= LIMIT:
    print("PASS(efficient)")
    raise SystemExit(0)

print("FAIL(regressed)")
raise SystemExit(1)
'''

# --------------------------------------------------------------------------

SPEC = dict(
    slug="weaving-pick-tension-report",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=[
        "compiled-artifact",
        "memoised-registry",
        "per-item-loop",
        "shed-plan",
        "textile",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
