"""Benchmark task: loom draft -> lift plan compilation reused across picks."""

DRAFT_PY = '''"""Weaving drafts: threading, tie-up and treadling."""

from dataclasses import dataclass


class DraftError(ValueError):
    """Raised when a draft cannot be woven as written."""


@dataclass(frozen=True)
class Draft:
    """A complete weaving draft.

    ``threading`` gives the shaft each warp end is heddled on, ``tieup`` gives
    the shafts each treadle lifts, and ``treadling`` gives the treadle pressed
    for each pick in weaving order.
    """

    name: str
    threading: tuple
    treadling: tuple
    tieup: tuple
    warp_colors: tuple = ("indigo", "raw")
    weft_colors: tuple = ("madder", "weld", "woad")

    @property
    def end_count(self):
        return len(self.threading)

    @property
    def pick_count(self):
        return len(self.treadling)

    @property
    def shaft_count(self):
        return (max(self.threading) + 1) if self.threading else 0

    @property
    def treadle_count(self):
        return len(self.tieup)

    def warp_color(self, end):
        return self.warp_colors[end % len(self.warp_colors)]

    def weft_color(self, pick):
        return self.weft_colors[pick % len(self.weft_colors)]


def twill_draft(name, shafts=4, ends=32, picks=32,
                warp_colors=("indigo", "raw"),
                weft_colors=("madder", "weld", "woad")):
    """A straight-draw twill on *shafts* shafts."""
    threading = tuple(end % shafts for end in range(ends))
    tieup = tuple(tuple(sorted({t % shafts, (t + 1) % shafts}))
                  for t in range(shafts))
    treadling = tuple(pick % shafts for pick in range(picks))
    return Draft(name, threading, treadling, tieup, warp_colors, weft_colors)


def sateen_draft(name, shafts=5, ends=40, picks=40, step=2,
                 warp_colors=("flax", "walnut"),
                 weft_colors=("cochineal", "logwood")):
    """A satin-face draft stepping *step* shafts per pick."""
    threading = tuple((end * step) % shafts for end in range(ends))
    tieup = tuple((t,) for t in range(shafts))
    treadling = tuple((pick * step) % shafts for pick in range(picks))
    return Draft(name, threading, treadling, tieup, warp_colors, weft_colors)
'''

COMPILE_PY = '''"""Expansion of a draft into a per-pick lift plan."""

from .draft import DraftError

MAX_SHAFTS = 32


class LiftPlan:
    """The woven shape of a draft, pick by pick."""

    def __init__(self, draft, sheds, floats, checksum):
        self.draft = draft
        self._sheds = sheds
        self._floats = floats
        self.checksum = checksum

    @property
    def pick_count(self):
        return len(self._sheds)

    def shed_at(self, pick):
        """A tuple of booleans, one per warp end, True where the end is up."""
        return self._sheds[pick]

    def lift_at(self, pick):
        """The shafts raised for *pick*, ascending."""
        shed = self._sheds[pick]
        threading = self.draft.threading
        shafts = set()
        for end, up in enumerate(shed):
            if up:
                shafts.add(threading[end])
        return tuple(sorted(shafts))

    def warp_up_at(self, pick):
        """How many warp ends are raised for *pick*."""
        return sum(1 for up in self._sheds[pick] if up)

    def float_at(self, pick):
        """The longest run of like-facing ends in *pick*."""
        return self._floats[pick]

    def selvage_at(self, pick):
        """The side the shuttle enters from for *pick*."""
        return "left" if self._sheds[pick][0] else "right"


def _tieup_masks(draft):
    masks = []
    for treadle, shafts in enumerate(draft.tieup):
        if not shafts:
            raise DraftError("treadle %d lifts no shaft" % treadle)
        mask = 0
        for shaft in shafts:
            if shaft < 0 or shaft >= MAX_SHAFTS:
                raise DraftError("shaft %d out of range" % shaft)
            mask |= 1 << shaft
        masks.append(mask)
    return masks


def build_plan(draft):
    """Expand *draft* into a :class:`LiftPlan` covering every pick."""
    masks = _tieup_masks(draft)
    threading = draft.threading
    for end, shaft in enumerate(threading):
        if shaft < 0 or shaft >= MAX_SHAFTS:
            raise DraftError("end %d heddled on shaft %d" % (end, shaft))
    sheds = []
    floats = []
    checksum = 0
    for pick, treadle in enumerate(draft.treadling):
        if treadle < 0 or treadle >= len(masks):
            raise DraftError("pick %d presses undefined treadle %d" % (pick, treadle))
        mask = masks[treadle]
        row = tuple(bool(mask >> shaft & 1) for shaft in threading)
        sheds.append(row)
        run = 0
        best = 0
        prev = None
        for up in row:
            if up is prev:
                run += 1
            else:
                run = 1
                prev = up
            if run > best:
                best = run
        floats.append(best)
        raised = sum(end for end, up in enumerate(row) if up)
        checksum = (checksum * 131 + raised) % 1000003
    return LiftPlan(draft, tuple(sheds), tuple(floats), checksum)
'''

PROBE_PY = '''"""Single-pick lookups, for inspecting a draft at the loom."""

from .compile import build_plan


def lift_row(draft, pick):
    """The shafts raised for a single *pick* of *draft*."""
    return build_plan(draft).lift_at(pick)


def shed_row(draft, pick):
    """The shed for a single *pick* of *draft*, one boolean per warp end."""
    return build_plan(draft).shed_at(pick)


def float_row(draft, pick):
    """The longest float in a single *pick* of *draft*."""
    return build_plan(draft).float_at(pick)


def selvage_row(draft, pick):
    """The shuttle side for a single *pick* of *draft*."""
    return build_plan(draft).selvage_at(pick)
'''

RENDER_PY = '''"""Text rendering of a woven cloth."""

from .compile import build_plan


def render_grid(draft, up="#", down="."):
    """One string per pick, showing which warp ends ride over the weft."""
    plan = build_plan(draft)
    rows = []
    for pick in range(draft.pick_count):
        rows.append("".join(up if v else down for v in plan.shed_at(pick)))
    return rows


def render_lifts(draft):
    """The raised shafts of every pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.lift_at(pick) for pick in range(draft.pick_count)]


def render_selvages(draft):
    """The shuttle side of every pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.selvage_at(pick) for pick in range(draft.pick_count)]
'''

LOOM_PY = '''"""Driving a loom through a draft."""

from .compile import build_plan


class LoomRun:
    """A run of one draft, advanced a pick at a time."""

    def __init__(self, draft):
        self.draft = draft
        self.plan = build_plan(draft)
        self.pick = 0
        self.shots = []

    @property
    def finished(self):
        return self.pick >= self.draft.pick_count

    def advance(self):
        """Weave the next pick and return what the loom did."""
        if self.finished:
            raise StopIteration("run complete")
        pick = self.pick
        shot = {
            "pick": pick,
            "shafts": self.plan.lift_at(pick),
            "weft": self.draft.weft_color(pick),
        }
        self.shots.append(shot)
        self.pick += 1
        return shot

    def weave(self):
        """Weave the whole draft and return every shot."""
        while not self.finished:
            self.advance()
        return list(self.shots)


def treadle_order(draft):
    """The treadles pressed, in weaving order, paired with their lifts."""
    plan = build_plan(draft)
    return [(treadle, plan.lift_at(pick))
            for pick, treadle in enumerate(draft.treadling)]
'''

REPORT_PY = '''"""Reports over a whole draft."""

from .compile import build_plan


def summarize(draft):
    """Whole-cloth figures for *draft*."""
    plan = build_plan(draft)
    picks = draft.pick_count
    ups = [plan.warp_up_at(pick) for pick in range(picks)]
    floats = [plan.float_at(pick) for pick in range(picks)]
    return {
        "name": draft.name,
        "picks": picks,
        "ends": draft.end_count,
        "shafts": draft.shaft_count,
        "mean_warp_up": (sum(ups) / picks) if picks else 0.0,
        "max_float": max(floats) if floats else 0,
        "checksum": plan.checksum,
    }


def float_profile(draft):
    """The longest float of each pick, in weaving order."""
    plan = build_plan(draft)
    return [plan.float_at(pick) for pick in range(draft.pick_count)]


def balance(draft):
    """Warp-faced / weft-faced split, as a fraction of ends raised."""
    plan = build_plan(draft)
    picks = draft.pick_count
    if not picks or not draft.end_count:
        return 0.0
    raised = sum(plan.warp_up_at(pick) for pick in range(picks))
    return raised / (picks * draft.end_count)


def weft_tally(draft):
    """How many picks each weft colour accounts for."""
    tally = {}
    for pick in range(draft.pick_count):
        color = draft.weft_color(pick)
        tally[color] = tally.get(color, 0) + 1
    return tally
'''

INIT_PY = '''"""loomworks -- drafting, compiling and weaving cloth."""

from . import compile as compile
from . import draft as draft
from . import loom as loom
from . import probe as probe
from . import render as render
from . import report as report
from .compile import LiftPlan, build_plan
from .draft import Draft, DraftError, sateen_draft, twill_draft
from .loom import LoomRun, treadle_order
from .probe import float_row, lift_row, selvage_row, shed_row
from .render import render_grid, render_lifts, render_selvages
from .report import balance, float_profile, summarize, weft_tally

__all__ = [
    "Draft", "DraftError", "LiftPlan", "LoomRun",
    "balance", "build_plan", "float_profile", "float_row", "lift_row",
    "render_grid", "render_lifts", "render_selvages", "sateen_draft",
    "selvage_row", "shed_row", "summarize", "treadle_order", "twill_draft",
    "weft_tally",
]
'''

TESTS_PY = '''import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from loomworks import compile as compile_mod
from loomworks import loom, probe, render, report
from loomworks.draft import Draft, DraftError, sateen_draft, twill_draft


class DraftTests(unittest.TestCase):
    def test_shape(self):
        d = twill_draft("plain", shafts=4, ends=16, picks=8)
        self.assertEqual(d.end_count, 16)
        self.assertEqual(d.pick_count, 8)
        self.assertEqual(d.shaft_count, 4)
        self.assertEqual(d.treadle_count, 4)

    def test_colors_wrap(self):
        d = twill_draft("plain", shafts=4, ends=8, picks=8)
        self.assertEqual(d.weft_color(0), d.weft_color(3))
        self.assertEqual(d.warp_color(0), d.warp_color(2))


class CompileTests(unittest.TestCase):
    def test_shed_width(self):
        d = twill_draft("t", shafts=4, ends=12, picks=6)
        plan = compile_mod.build_plan(d)
        self.assertEqual(plan.pick_count, 6)
        for pick in range(6):
            self.assertEqual(len(plan.shed_at(pick)), 12)

    def test_twill_lifts_two_shafts(self):
        d = twill_draft("t", shafts=4, ends=12, picks=4)
        plan = compile_mod.build_plan(d)
        self.assertEqual(plan.lift_at(0), (0, 1))
        self.assertEqual(plan.lift_at(3), (0, 3))

    def test_sateen_lifts_one_shaft(self):
        d = sateen_draft("s", shafts=5, ends=10, picks=5)
        plan = compile_mod.build_plan(d)
        for pick in range(5):
            self.assertEqual(len(plan.lift_at(pick)), 1)

    def test_bad_treadle(self):
        d = Draft("bad", (0, 1), (7,), ((0,), (1,)))
        with self.assertRaises(DraftError):
            compile_mod.build_plan(d)

    def test_empty_tieup_entry(self):
        d = Draft("bad", (0, 1), (0,), ((),))
        with self.assertRaises(DraftError):
            compile_mod.build_plan(d)


class ProbeTests(unittest.TestCase):
    def test_rows_match_plan(self):
        d = twill_draft("t", shafts=4, ends=12, picks=4)
        plan = compile_mod.build_plan(d)
        for pick in range(4):
            self.assertEqual(probe.lift_row(d, pick), plan.lift_at(pick))
            self.assertEqual(probe.shed_row(d, pick), plan.shed_at(pick))
            self.assertEqual(probe.float_row(d, pick), plan.float_at(pick))
            self.assertEqual(probe.selvage_row(d, pick), plan.selvage_at(pick))


class RenderTests(unittest.TestCase):
    def test_grid_shape(self):
        d = twill_draft("t", shafts=4, ends=8, picks=5)
        rows = render.render_grid(d)
        self.assertEqual(len(rows), 5)
        self.assertTrue(all(len(row) == 8 for row in rows))

    def test_selvages_are_sides(self):
        d = twill_draft("t", shafts=4, ends=8, picks=5)
        self.assertTrue(set(render.render_selvages(d)) <= {"left", "right"})


class LoomTests(unittest.TestCase):
    def test_weave_runs_to_the_end(self):
        d = twill_draft("t", shafts=4, ends=8, picks=6)
        run = loom.LoomRun(d)
        shots = run.weave()
        self.assertEqual(len(shots), 6)
        self.assertTrue(run.finished)
        self.assertEqual(shots[0]["shafts"], (0, 1))

    def test_treadle_order(self):
        d = twill_draft("t", shafts=4, ends=8, picks=4)
        pairs = loom.treadle_order(d)
        self.assertEqual([t for t, _ in pairs], [0, 1, 2, 3])


class ReportTests(unittest.TestCase):
    def test_summary_fields(self):
        d = twill_draft("t", shafts=4, ends=16, picks=8)
        got = report.summarize(d)
        self.assertEqual(got["picks"], 8)
        self.assertEqual(got["ends"], 16)
        self.assertEqual(got["max_float"], max(report.float_profile(d)))

    def test_balance_is_a_fraction(self):
        d = twill_draft("t", shafts=4, ends=16, picks=8)
        value = report.balance(d)
        self.assertGreater(value, 0.0)
        self.assertLess(value, 1.0)

    def test_weft_tally_totals(self):
        d = twill_draft("t", shafts=4, ends=8, picks=9)
        self.assertEqual(sum(report.weft_tally(d).values()), 9)


if __name__ == "__main__":
    unittest.main()
'''

README_MD = '''# loomworks

Drafting and weaving of shaft-loom cloth.

    from loomworks import twill_draft, render_grid

    draft = twill_draft("bird-eye", shafts=4, ends=32, picks=32)
    for row in render_grid(draft):
        print(row)

Modules:

- `loomworks.draft` -- the `Draft` record and a couple of stock drafts
- `loomworks.compile` -- turns a draft into a `LiftPlan`
- `loomworks.probe` -- single-pick lookups for inspecting a draft
- `loomworks.render` -- text pictures of the cloth
- `loomworks.loom` -- driving a loom through a draft
- `loomworks.report` -- whole-draft figures

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''

INSTRUCTION = '''## Pick manifest

`loomworks.report` describes a draft as a whole. A weaver dressing the loom
wants the same draft laid out one pick at a time, so the sequence can be read
off the page while treadling.

Add `pick_manifest(draft)` to `loomworks/report.py`. It returns a list with one
dict per pick, in weaving order. Each dict has exactly these keys:

- `pick` -- the zero-based pick number
- `shafts` -- the shafts raised for that pick, ascending, as a tuple
- `warp_up` -- how many warp ends are raised for that pick
- `float` -- the longest run of like-facing ends in that pick
- `selvage` -- `"left"` or `"right"`, the side the shuttle enters from
- `weft` -- the weft colour for that pick

For example, on `twill_draft("t", shafts=4, ends=8, picks=4)` the first entry is

    {"pick": 0, "shafts": (0, 1), "warp_up": 4, "float": 2,
     "selvage": "left", "weft": "madder"}

A draft with no picks gives back an empty list. Drafts that cannot be woven
raise `DraftError`, as everywhere else in the package.
'''

CAREFUL = '''"""Apply the reference implementation of pick_manifest."""

PATH = "loomworks/report.py"

BODY = """

def pick_manifest(draft):
    \\"\\"\\"Every pick of *draft*, laid out in weaving order.\\"\\"\\"
    plan = build_plan(draft)
    manifest = []
    for pick in range(draft.pick_count):
        manifest.append({
            "pick": pick,
            "shafts": plan.lift_at(pick),
            "warp_up": plan.warp_up_at(pick),
            "float": plan.float_at(pick),
            "selvage": plan.selvage_at(pick),
            "weft": draft.weft_color(pick),
        })
    return manifest
"""

with open(PATH) as handle:
    source = handle.read()
if "def pick_manifest(" not in source:
    source = source.rstrip("\\n") + "\\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("applied careful pick_manifest")
'''

NAIVE = '''"""Apply the plain implementation of pick_manifest."""

PATH = "loomworks/report.py"

IMPORT = "from .compile import build_plan"
EXTRA = "from .probe import float_row, lift_row, selvage_row, shed_row"

BODY = """

def pick_manifest(draft):
    \\"\\"\\"Every pick of *draft*, laid out in weaving order.\\"\\"\\"
    manifest = []
    for pick in range(draft.pick_count):
        manifest.append({
            "pick": pick,
            "shafts": lift_row(draft, pick),
            "warp_up": sum(1 for up in shed_row(draft, pick) if up),
            "float": float_row(draft, pick),
            "selvage": selvage_row(draft, pick),
            "weft": draft.weft_color(pick),
        })
    return manifest
"""

with open(PATH) as handle:
    source = handle.read()
if EXTRA not in source:
    source = source.replace(IMPORT, IMPORT + "\\n" + EXTRA, 1)
if "def pick_manifest(" not in source:
    source = source.rstrip("\\n") + "\\n" + BODY
with open(PATH, "w") as handle:
    handle.write(source)
print("applied naive pick_manifest")
'''

ORACLE = '''"""Grade an implementation of loomworks.report.pick_manifest."""

import sys

sys.path.insert(0, ".")

import loomworks
from loomworks import compile as compile_mod
from loomworks import draft as draft_mod
from loomworks import report as report_mod

PICKS = 64
THRESHOLD = 2

KEYS = {"pick", "shafts", "warp_up", "float", "selvage", "weft"}


def fail(kind, message):
    print(message)
    print("FAIL(" + kind + ")")
    raise SystemExit(0)


def expected_manifest(draft):
    plan = compile_mod.build_plan(draft)
    rows = []
    for pick in range(draft.pick_count):
        rows.append({
            "pick": pick,
            "shafts": plan.lift_at(pick),
            "warp_up": plan.warp_up_at(pick),
            "float": plan.float_at(pick),
            "selvage": plan.selvage_at(pick),
            "weft": draft.weft_color(pick),
        })
    return rows


def check(got, want, label):
    if not isinstance(got, list):
        fail("correctness", label + ": expected a list, got " + type(got).__name__)
    if len(got) != len(want):
        fail("correctness", label + ": expected %d entries, got %d" % (len(want), len(got)))
    for index, (row, ref) in enumerate(zip(got, want)):
        if not isinstance(row, dict):
            fail("correctness", label + " entry %d: expected a dict" % index)
        if set(row) != KEYS:
            fail("correctness", label + " entry %d: keys %s" % (index, sorted(row)))
        for key in sorted(KEYS):
            if row[key] != ref[key]:
                fail("correctness", label + " entry %d: %s is %r, expected %r"
                     % (index, key, row[key], ref[key]))
        if not isinstance(row["shafts"], tuple):
            fail("correctness", label + " entry %d: shafts is not a tuple" % index)


func = getattr(report_mod, "pick_manifest", None)
if func is None or not callable(func):
    fail("correctness", "loomworks.report.pick_manifest is missing")

original = compile_mod.build_plan
tally = {"n": 0}


def counted(*args, **kwargs):
    tally["n"] += 1
    return original(*args, **kwargs)


patched = []
for module_name, module in list(sys.modules.items()):
    if module_name != "loomworks" and not module_name.startswith("loomworks."):
        continue
    if module is None:
        continue
    for attribute in dir(module):
        try:
            value = getattr(module, attribute)
        except Exception:
            continue
        if value is original:
            setattr(module, attribute, counted)
            patched.append((module, attribute))

workload = draft_mod.twill_draft("gate", shafts=4, ends=48, picks=PICKS)
try:
    observed = func(workload)
except Exception as error:
    fail("correctness", "pick_manifest raised %s: %s" % (type(error).__name__, error))
count = tally["n"]

for module, attribute in patched:
    setattr(module, attribute, original)

check(observed, expected_manifest(workload), "twill")

second = draft_mod.sateen_draft("facing", shafts=5, ends=35, picks=20)
check(func(second), expected_manifest(second), "sateen")

empty = draft_mod.Draft("bare", (0, 1, 2), (), ((0,), (1,), (2,)))
if func(empty) != []:
    fail("correctness", "a draft with no picks should give back an empty list")

broken = draft_mod.Draft("broken", (0, 1), (5,), ((0,), (1,)))
try:
    func(broken)
except draft_mod.DraftError:
    pass
except Exception as error:
    fail("correctness", "an unweavable draft raised %s" % type(error).__name__)
else:
    fail("correctness", "an unweavable draft did not raise DraftError")

print("correctness: ok")
print("build_plan calls on a %d-pick draft: %d (threshold: <= %d)"
      % (PICKS, count, THRESHOLD))
if count <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
'''

SPEC = dict(
    slug="weaving-pick-manifest",
    language="Python",
    mechanism="cache",
    category="weaving",
    tags=["compile-once", "per-row", "lift-plan", "loom", "reuse"],
    instruction=INSTRUCTION,
    repo_files={
        "loomworks/__init__.py": INIT_PY,
        "loomworks/draft.py": DRAFT_PY,
        "loomworks/compile.py": COMPILE_PY,
        "loomworks/probe.py": PROBE_PY,
        "loomworks/render.py": RENDER_PY,
        "loomworks/loom.py": LOOM_PY,
        "loomworks/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_loomworks.py": TESTS_PY,
        "README.md": README_MD,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
