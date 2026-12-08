"""Benchmark task: hoisting-load-share.

Forked contract: a rolled-mass index is built once per lift plan and reused by
every consumer; a new per-row manifest column can be served from that index, or
recomputed per row through a recursive helper that the same file already imports.
"""

INSTRUCTION = '''## Add a `share` column to the lift manifest

Riggers reading a manifest want to see how much of the whole lift each crate
accounts for, so they can tell which nested assembly dominates the hook.

Extend `render_manifest()` so that every row it returns carries one extra key:

- `share` -- the crate's rolled mass (its own net mass plus everything nested
  inside it) as a percentage of the rolled mass of the plan's root crate,
  rounded to two decimal places.

So the root crate's row reads `100.0`, and a crate holding a quarter of the lift
reads `25.0`. If the plan's root crate has a rolled mass of zero, every row reads
`0.0`.

Leave the existing keys, their values, and the row ordering exactly as they are.
'''


CRATES_PY = '''"""Crate assemblies: the things a rigging loft actually hooks onto."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Item:
    """A single packed article inside a crate."""

    label: str
    kg: float


@dataclass
class Crate:
    """A crate, optionally holding other crates nested inside it.

    ``tag`` is the stencil on the outside of the crate and is unique within an
    assembly. ``tare_kg`` is the empty crate itself; ``items`` are the articles
    packed directly into it; ``nested`` are whole crates struck down inside it.
    """

    tag: str
    tare_kg: float = 0.0
    items: list = field(default_factory=list)
    nested: list = field(default_factory=list)

    def stow(self, crate):
        """Strike ``crate`` down inside this one and hand it back."""
        self.nested.append(crate)
        return crate

    def pack(self, label, kg):
        """Pack a loose article directly into this crate."""
        self.items.append(Item(label, kg))
        return self


def walk(crate):
    """Yield ``crate`` and everything nested inside it, outermost first."""
    yield crate
    for child in crate.nested:
        yield from walk(child)


def find(root, tag):
    """Return the crate stencilled ``tag`` somewhere under ``root``."""
    for crate in walk(root):
        if crate.tag == tag:
            return crate
    raise KeyError(tag)


def duplicate_tags(root):
    """Return the tags that appear more than once under ``root``."""
    seen = {}
    for crate in walk(root):
        seen[crate.tag] = seen.get(crate.tag, 0) + 1
    return sorted(tag for tag, n in seen.items() if n > 1)
'''


ROLLUP_PY = '''"""Mass arithmetic over a crate assembly."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Entry:
    """What the loft knows about one crate once an assembly has been read."""

    tag: str
    net_kg: float
    rolled_kg: float
    parent: Optional[str]
    depth: int


def net_mass(crate):
    """Mass of one crate on its own: the tare plus whatever is packed in it."""
    total = crate.tare_kg
    for item in crate.items:
        total += item.kg
    return total


def subtree_mass(crate):
    """Mass of ``crate`` together with every crate nested inside it."""
    total = net_mass(crate)
    for child in crate.nested:
        total += subtree_mass(child)
    return total


class Rollup:
    """Mass figures for every crate in one assembly, keyed by stencil tag."""

    def __init__(self, entries):
        self._entries = entries

    def entry(self, tag):
        return self._entries[tag]

    def tags(self):
        return list(self._entries)

    def children_of(self, tag):
        return [e.tag for e in self._entries.values() if e.parent == tag]

    def heaviest(self, n=1):
        ordered = sorted(self._entries.values(), key=lambda e: -e.rolled_kg)
        return [e.tag for e in ordered[:n]]

    def __contains__(self, tag):
        return tag in self._entries

    def __len__(self):
        return len(self._entries)


def build_rollup(root):
    """Read an assembly and return the :class:`Rollup` describing it."""
    entries = {}

    def visit(crate, parent, depth):
        net = net_mass(crate)
        rolled = net
        for child in crate.nested:
            rolled += visit(child, crate.tag, depth + 1)
        entries[crate.tag] = Entry(crate.tag, net, rolled, parent, depth)
        return rolled

    visit(root, None, 0)
    return Rollup(entries)
'''


SLINGS_PY = '''"""Sling selection for a hooked crate."""

SLING_STEPS = (
    (500.0, "webbing-round"),
    (2000.0, "chain-2t"),
    (8000.0, "chain-8t"),
    (25000.0, "chain-25t"),
)


def sling_for(rollup, tag):
    """Pick the sling that will carry the crate stencilled ``tag``."""
    load = rollup.entry(tag).rolled_kg
    for limit, name in SLING_STEPS:
        if load <= limit:
            return name
    return "spreader-bar"


def sling_schedule(plan):
    """Sling choice for every crate in ``plan``, keyed by tag."""
    rollup = plan.rollup
    return {tag: sling_for(rollup, tag) for tag in rollup.tags()}


def sling_tally(plan):
    """How many of each sling the loft has to draw for ``plan``."""
    tally = {}
    for name in sling_schedule(plan).values():
        tally[name] = tally.get(name, 0) + 1
    return tally
'''


INTAKE_PY = '''"""Goods-in checks, run before an assembly is ever hooked."""

from .crates import duplicate_tags, walk
from .rollup import net_mass, subtree_mass

MAX_INTAKE_KG = 12000.0
MAX_CRATE_KG = 3000.0


class IntakeError(ValueError):
    """Raised when an assembly may not be accepted onto the pad."""


def check_intake(crate):
    """Accept a loose assembly onto the pad and return its gross mass."""
    dupes = duplicate_tags(crate)
    if dupes:
        raise IntakeError("repeated stencil: %s" % ", ".join(dupes))
    gross = subtree_mass(crate)
    if gross > MAX_INTAKE_KG:
        raise IntakeError("assembly %s is %.1f kg, pad takes %.1f kg"
                          % (crate.tag, gross, MAX_INTAKE_KG))
    return gross


def overweight_crates(root):
    """Tags of crates whose own contents exceed the single-crate limit."""
    return [c.tag for c in walk(root) if net_mass(c) > MAX_CRATE_KG]
'''


PLAN_PY = '''"""A lift plan: one assembly, one rig, one hook."""

from .crates import walk
from .rollup import build_rollup


class LiftPlan:
    """An assembly booked against a rig of a given capacity."""

    def __init__(self, root, rig_capacity_kg=8000.0, site="yard"):
        self.root = root
        self.rig_capacity_kg = rig_capacity_kg
        self.site = site
        self._rollup = None

    @property
    def rollup(self):
        """Mass figures for this plan's assembly."""
        if self._rollup is None:
            self._rollup = build_rollup(self.root)
        return self._rollup

    def crates(self):
        return list(walk(self.root))

    def gross_kg(self):
        return self.rollup.entry(self.root.tag).rolled_kg

    def headroom_kg(self):
        return self.rig_capacity_kg - self.gross_kg()

    def over_capacity(self):
        return self.headroom_kg() < 0

    def deepest(self):
        return max(self.rollup.entry(t).depth for t in self.rollup.tags())
'''


MANIFEST_PY = '''"""The paper that goes up to the cab."""

from dataclasses import dataclass

from .crates import walk
from .rollup import Rollup, subtree_mass
from .slings import sling_for


@dataclass
class Context:
    """Everything a manifest row is allowed to look at."""

    rollup: Rollup
    root: object
    capacity_kg: float


def _row(crate, ctx):
    entry = ctx.rollup.entry(crate.tag)
    return {
        "tag": crate.tag,
        "parent": entry.parent,
        "depth": entry.depth,
        "net_kg": round(entry.net_kg, 2),
        "sling": sling_for(ctx.rollup, crate.tag),
    }


def render_manifest(plan):
    """One row per crate in ``plan``, outermost crate first."""
    ctx = Context(plan.rollup, plan.root, plan.rig_capacity_kg)
    return [_row(crate, ctx) for crate in walk(plan.root)]


def manifest_lines(plan):
    """The manifest formatted for the clipboard in the cab."""
    lines = []
    for row in render_manifest(plan):
        lines.append("%s%-12s %8.2f kg  %s"
                     % ("  " * row["depth"], row["tag"], row["net_kg"], row["sling"]))
    return lines


def crate_card(crate):
    """A summary for a loose crate that has not been booked onto a plan."""
    return {
        "tag": crate.tag,
        "gross_kg": round(subtree_mass(crate), 2),
        "nested": len(crate.nested),
    }
'''


INIT_PY = '''"""liftplan -- planning aid for crane lifts of nested crate assemblies."""

from .crates import Crate, Item, find, walk
from .intake import IntakeError, check_intake
from .manifest import crate_card, manifest_lines, render_manifest
from .plan import LiftPlan
from .rollup import build_rollup, net_mass, subtree_mass
from .slings import sling_for, sling_schedule

__all__ = [
    "Crate",
    "Item",
    "IntakeError",
    "LiftPlan",
    "build_rollup",
    "check_intake",
    "crate_card",
    "find",
    "manifest_lines",
    "net_mass",
    "render_manifest",
    "sling_for",
    "sling_schedule",
    "subtree_mass",
    "walk",
]
'''


FIXTURES_PY = '''"""Shared assemblies for the test suite."""

from liftplan.crates import Crate


def sample_assembly():
    """A skid holding two sub-crates, one of which holds a third."""
    root = Crate("skid-a", tare_kg=40.0)
    root.pack("dunnage", 10.0)

    motor = root.stow(Crate("motor-box", tare_kg=60.0))
    motor.pack("stator", 220.0)
    motor.pack("rotor", 120.0)

    spares = root.stow(Crate("spares", tare_kg=25.0))
    spares.pack("seals", 5.0)

    tools = spares.stow(Crate("tool-tray", tare_kg=8.0))
    tools.pack("wrenches", 12.0)
    return root
'''


TEST_ROLLUP_PY = '''import unittest

from liftplan.crates import Crate, walk
from liftplan.rollup import build_rollup, net_mass, subtree_mass

from tests.fixtures import sample_assembly


class NetMassTest(unittest.TestCase):
    def test_empty_crate_is_its_tare(self):
        self.assertEqual(net_mass(Crate("bare", tare_kg=17.5)), 17.5)

    def test_packed_articles_count(self):
        crate = Crate("packed", tare_kg=10.0)
        crate.pack("a", 1.5)
        crate.pack("b", 2.5)
        self.assertEqual(net_mass(crate), 14.0)

    def test_nested_crates_do_not_count(self):
        crate = Crate("outer", tare_kg=10.0)
        crate.stow(Crate("inner", tare_kg=99.0))
        self.assertEqual(net_mass(crate), 10.0)


class SubtreeMassTest(unittest.TestCase):
    def test_matches_hand_sum(self):
        self.assertEqual(subtree_mass(sample_assembly()), 500.0)

    def test_leaf_equals_net(self):
        crate = Crate("leaf", tare_kg=3.0)
        self.assertEqual(subtree_mass(crate), net_mass(crate))


class RollupTest(unittest.TestCase):
    def setUp(self):
        self.root = sample_assembly()
        self.rollup = build_rollup(self.root)

    def test_covers_every_crate(self):
        self.assertEqual(len(self.rollup), len(list(walk(self.root))))

    def test_rolled_agrees_with_subtree_mass(self):
        for crate in walk(self.root):
            self.assertAlmostEqual(
                self.rollup.entry(crate.tag).rolled_kg, subtree_mass(crate))

    def test_net_agrees_with_net_mass(self):
        for crate in walk(self.root):
            self.assertAlmostEqual(
                self.rollup.entry(crate.tag).net_kg, net_mass(crate))

    def test_parent_and_depth(self):
        self.assertIsNone(self.rollup.entry("skid-a").parent)
        self.assertEqual(self.rollup.entry("skid-a").depth, 0)
        self.assertEqual(self.rollup.entry("tool-tray").parent, "spares")
        self.assertEqual(self.rollup.entry("tool-tray").depth, 2)

    def test_children_of(self):
        self.assertEqual(sorted(self.rollup.children_of("skid-a")),
                         ["motor-box", "spares"])

    def test_heaviest(self):
        self.assertEqual(self.rollup.heaviest(2), ["skid-a", "motor-box"])

    def test_membership(self):
        self.assertIn("spares", self.rollup)
        self.assertNotIn("nowhere", self.rollup)


if __name__ == "__main__":
    unittest.main()
'''


TEST_PLAN_PY = '''import unittest

from liftplan.crates import Crate
from liftplan.plan import LiftPlan

from tests.fixtures import sample_assembly


class LiftPlanTest(unittest.TestCase):
    def setUp(self):
        self.plan = LiftPlan(sample_assembly(), rig_capacity_kg=800.0)

    def test_gross(self):
        self.assertEqual(self.plan.gross_kg(), 500.0)

    def test_headroom(self):
        self.assertEqual(self.plan.headroom_kg(), 300.0)
        self.assertFalse(self.plan.over_capacity())

    def test_over_capacity(self):
        tight = LiftPlan(sample_assembly(), rig_capacity_kg=200.0)
        self.assertTrue(tight.over_capacity())

    def test_crates_are_pre_order(self):
        self.assertEqual([c.tag for c in self.plan.crates()],
                         ["skid-a", "motor-box", "spares", "tool-tray"])

    def test_deepest(self):
        self.assertEqual(self.plan.deepest(), 2)

    def test_rollup_is_stable(self):
        self.assertIs(self.plan.rollup, self.plan.rollup)

    def test_single_crate_plan(self):
        plan = LiftPlan(Crate("solo", tare_kg=12.0))
        self.assertEqual(plan.gross_kg(), 12.0)
        self.assertEqual(plan.deepest(), 0)


if __name__ == "__main__":
    unittest.main()
'''


TEST_MANIFEST_PY = '''import unittest

from liftplan.crates import Crate
from liftplan.manifest import crate_card, manifest_lines, render_manifest
from liftplan.plan import LiftPlan

from tests.fixtures import sample_assembly


class RenderManifestTest(unittest.TestCase):
    def setUp(self):
        self.plan = LiftPlan(sample_assembly(), rig_capacity_kg=900.0)
        self.rows = render_manifest(self.plan)

    def test_one_row_per_crate(self):
        self.assertEqual(len(self.rows), 4)

    def test_order_is_outermost_first(self):
        self.assertEqual([r["tag"] for r in self.rows],
                         ["skid-a", "motor-box", "spares", "tool-tray"])

    def test_required_keys(self):
        for row in self.rows:
            for key in ("tag", "parent", "depth", "net_kg", "sling"):
                self.assertIn(key, row)

    def test_net_kg(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertEqual(by_tag["motor-box"]["net_kg"], 400.0)
        self.assertEqual(by_tag["tool-tray"]["net_kg"], 20.0)

    def test_parent_and_depth(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertIsNone(by_tag["skid-a"]["parent"])
        self.assertEqual(by_tag["tool-tray"]["parent"], "spares")
        self.assertEqual(by_tag["tool-tray"]["depth"], 2)

    def test_sling_reflects_rolled_mass(self):
        by_tag = {r["tag"]: r for r in self.rows}
        self.assertEqual(by_tag["skid-a"]["sling"], "webbing-round")


class ManifestLinesTest(unittest.TestCase):
    def test_indents_by_depth(self):
        plan = LiftPlan(sample_assembly())
        lines = manifest_lines(plan)
        self.assertEqual(len(lines), 4)
        self.assertTrue(lines[0].startswith("skid-a"))
        self.assertTrue(lines[3].startswith("    tool-tray"))


class CrateCardTest(unittest.TestCase):
    def test_card_for_loose_crate(self):
        card = crate_card(sample_assembly())
        self.assertEqual(card["tag"], "skid-a")
        self.assertEqual(card["gross_kg"], 500.0)
        self.assertEqual(card["nested"], 2)

    def test_card_for_bare_crate(self):
        card = crate_card(Crate("bare", tare_kg=4.25))
        self.assertEqual(card["gross_kg"], 4.25)
        self.assertEqual(card["nested"], 0)


if __name__ == "__main__":
    unittest.main()
'''


TEST_INTAKE_PY = '''import unittest

from liftplan.crates import Crate
from liftplan.intake import IntakeError, check_intake, overweight_crates

from tests.fixtures import sample_assembly


class CheckIntakeTest(unittest.TestCase):
    def test_accepts_sample(self):
        self.assertEqual(check_intake(sample_assembly()), 500.0)

    def test_rejects_repeated_stencil(self):
        root = Crate("dup", tare_kg=1.0)
        root.stow(Crate("dup", tare_kg=1.0))
        with self.assertRaises(IntakeError):
            check_intake(root)

    def test_rejects_overweight_assembly(self):
        root = Crate("heavy", tare_kg=20000.0)
        with self.assertRaises(IntakeError):
            check_intake(root)


class OverweightCratesTest(unittest.TestCase):
    def test_none_in_sample(self):
        self.assertEqual(overweight_crates(sample_assembly()), [])

    def test_flags_single_fat_crate(self):
        root = Crate("skid", tare_kg=10.0)
        root.stow(Crate("anvil", tare_kg=4000.0))
        self.assertEqual(overweight_crates(root), ["anvil"])


if __name__ == "__main__":
    unittest.main()
'''


TEST_SLINGS_PY = '''import unittest

from liftplan.crates import Crate
from liftplan.plan import LiftPlan
from liftplan.rollup import build_rollup
from liftplan.slings import sling_for, sling_schedule, sling_tally

from tests.fixtures import sample_assembly


class SlingForTest(unittest.TestCase):
    def test_light_crate_gets_webbing(self):
        rollup = build_rollup(Crate("light", tare_kg=100.0))
        self.assertEqual(sling_for(rollup, "light"), "webbing-round")

    def test_steps_up_with_load(self):
        rollup = build_rollup(Crate("mid", tare_kg=1500.0))
        self.assertEqual(sling_for(rollup, "mid"), "chain-2t")

    def test_beyond_the_table(self):
        rollup = build_rollup(Crate("monster", tare_kg=90000.0))
        self.assertEqual(sling_for(rollup, "monster"), "spreader-bar")

    def test_uses_rolled_not_net(self):
        root = Crate("outer", tare_kg=10.0)
        root.stow(Crate("inner", tare_kg=3000.0))
        rollup = build_rollup(root)
        self.assertEqual(sling_for(rollup, "outer"), "chain-8t")


class SlingScheduleTest(unittest.TestCase):
    def test_covers_every_crate(self):
        plan = LiftPlan(sample_assembly())
        schedule = sling_schedule(plan)
        self.assertEqual(sorted(schedule),
                         ["motor-box", "skid-a", "spares", "tool-tray"])

    def test_tally(self):
        plan = LiftPlan(sample_assembly())
        self.assertEqual(sling_tally(plan), {"webbing-round": 4})


if __name__ == "__main__":
    unittest.main()
'''


ORACLE = '''"""Grader for hoisting-load-share."""

import os
import subprocess
import sys


def bail(kind, detail):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def build_spine(n):
    """A deep assembly: a spine of ``n`` crates, each carrying one leaf."""
    from liftplan.crates import Crate

    root = Crate("spine-0", tare_kg=25.0)
    root.pack("pad", 5.0)
    node = root
    for i in range(1, n):
        child = Crate("spine-%d" % i, tare_kg=20.0 + i)
        child.pack("pack-%d" % i, 3.0)
        leaf = Crate("leaf-%d" % i, tare_kg=8.0)
        leaf.pack("bit-%d" % i, 1.5)
        child.stow(leaf)
        node.stow(child)
        node = child
    return root


def main():
    root_dir = os.getcwd()
    sys.path.insert(0, root_dir)

    # ---- functional gate -------------------------------------------------
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"],
                          cwd=root_dir, capture_output=True, text=True)
    if proc.returncode != 0:
        bail("correctness", (proc.stdout + proc.stderr)[-3000:])

    try:
        from liftplan.crates import Crate, walk
        from liftplan.manifest import render_manifest
        from liftplan.plan import LiftPlan
        import liftplan.rollup as rollup_mod
    except Exception as exc:  # pragma: no cover
        bail("correctness", "import failed: %r" % (exc,))

    def ref_net(crate):
        return crate.tare_kg + sum(item.kg for item in crate.items)

    def ref_rolled(crate):
        return ref_net(crate) + sum(ref_rolled(c) for c in crate.nested)

    def sample():
        root = Crate("skid-a", tare_kg=40.0)
        root.pack("dunnage", 10.0)
        motor = root.stow(Crate("motor-box", tare_kg=60.0))
        motor.pack("stator", 220.0)
        motor.pack("rotor", 120.0)
        spares = root.stow(Crate("spares", tare_kg=25.0))
        spares.pack("seals", 5.0)
        tools = spares.stow(Crate("tool-tray", tare_kg=8.0))
        tools.pack("wrenches", 12.0)
        return root

    root = sample()
    plan = LiftPlan(root, rig_capacity_kg=900.0)
    try:
        rows = render_manifest(plan)
    except Exception as exc:
        bail("correctness", "render_manifest raised: %r" % (exc,))

    crates = list(walk(root))
    if len(rows) != len(crates):
        bail("correctness", "expected %d rows, got %d" % (len(crates), len(rows)))
    if [r.get("tag") for r in rows] != [c.tag for c in crates]:
        bail("correctness", "row ordering changed")

    gross = ref_rolled(root)
    for row, crate in zip(rows, crates):
        for key in ("tag", "parent", "depth", "net_kg", "sling"):
            if key not in row:
                bail("correctness", "row %s lost key %r" % (crate.tag, key))
        if "share" not in row:
            bail("correctness", "row %s has no 'share' key" % crate.tag)
        want = round(ref_rolled(crate) / gross * 100.0, 2)
        got = row["share"]
        if not isinstance(got, (int, float)) or abs(float(got) - want) > 1e-6:
            bail("correctness",
                 "row %s: share %r, expected %r" % (crate.tag, got, want))
    if abs(float(rows[0]["share"]) - 100.0) > 1e-6:
        bail("correctness", "root row share must be 100.0")

    # a weightless assembly must not blow up
    hollow = Crate("hollow", tare_kg=0.0)
    hollow.stow(Crate("hollow-inner", tare_kg=0.0))
    try:
        hollow_rows = render_manifest(LiftPlan(hollow))
    except Exception as exc:
        bail("correctness", "zero-mass assembly raised: %r" % (exc,))
    for row in hollow_rows:
        if abs(float(row["share"]) - 0.0) > 1e-6:
            bail("correctness", "zero-mass assembly: share %r, expected 0.0"
                 % (row["share"],))

    # ---- cost gate -------------------------------------------------------
    original = rollup_mod.net_mass
    state = {"n": 0}

    def counted(crate):
        state["n"] += 1
        return original(crate)

    rollup_mod.net_mass = counted

    big = build_spine(32)
    nodes = list(walk(big))
    big_plan = LiftPlan(big, rig_capacity_kg=1000000.0)

    state["n"] = 0
    render_manifest(big_plan)          # first use of this workload
    observed = state["n"]
    rollup_mod.net_mass = original

    threshold = 3 * len(nodes)
    print("crates in workload: %d" % len(nodes))
    print("net_mass calls on first manifest render: %d" % observed)
    print("threshold: %d" % threshold)
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
'''


_ROW_ANCHOR = """    entry = ctx.rollup.entry(crate.tag)
    return {
"""

_KEY_ANCHOR = """        "sling": sling_for(ctx.rollup, crate.tag),
"""

_APPLY_TAIL = '''
path = "liftplan/manifest.py"
src = open(path).read()
for anchor in (ROW_ANCHOR, KEY_ANCHOR):
    assert src.count(anchor) == 1, "anchor not found exactly once: %r" % anchor
src = src.replace(ROW_ANCHOR, ROW_REPLACEMENT)
src = src.replace(KEY_ANCHOR, KEY_REPLACEMENT)
open(path, "w").write(src)
print("patched " + path)
'''


CAREFUL = '''"""Apply the careful implementation of the share column."""

ROW_ANCHOR = %r

ROW_REPLACEMENT = """    entry = ctx.rollup.entry(crate.tag)
    gross = ctx.rollup.entry(ctx.root.tag).rolled_kg
    share = round(entry.rolled_kg / gross * 100.0, 2) if gross else 0.0
    return {
"""

KEY_ANCHOR = %r

KEY_REPLACEMENT = """        "sling": sling_for(ctx.rollup, crate.tag),
        "share": share,
"""
%s''' % (_ROW_ANCHOR, _KEY_ANCHOR, _APPLY_TAIL)


NAIVE = '''"""Apply the naive implementation of the share column."""

ROW_ANCHOR = %r

ROW_REPLACEMENT = """    entry = ctx.rollup.entry(crate.tag)
    gross = subtree_mass(ctx.root)
    share = round(subtree_mass(crate) / gross * 100.0, 2) if gross else 0.0
    return {
"""

KEY_ANCHOR = %r

KEY_REPLACEMENT = """        "sling": sling_for(ctx.rollup, crate.tag),
        "share": share,
"""
%s''' % (_ROW_ANCHOR, _KEY_ANCHOR, _APPLY_TAIL)


SPEC = dict(
    slug="hoisting-load-share",
    language="Python",
    mechanism="index",
    category="hoisting",
    tags=["rollup", "tree", "manifest", "rigging", "per-node-measure"],
    instruction=INSTRUCTION,
    repo_files={
        "liftplan/__init__.py": INIT_PY,
        "liftplan/crates.py": CRATES_PY,
        "liftplan/rollup.py": ROLLUP_PY,
        "liftplan/slings.py": SLINGS_PY,
        "liftplan/intake.py": INTAKE_PY,
        "liftplan/plan.py": PLAN_PY,
        "liftplan/manifest.py": MANIFEST_PY,
        "tests/__init__.py": "",
        "tests/fixtures.py": FIXTURES_PY,
        "tests/test_rollup.py": TEST_ROLLUP_PY,
        "tests/test_plan.py": TEST_PLAN_PY,
        "tests/test_manifest.py": TEST_MANIFEST_PY,
        "tests/test_intake.py": TEST_INTAKE_PY,
        "tests/test_slings.py": TEST_SLINGS_PY,
    },
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
