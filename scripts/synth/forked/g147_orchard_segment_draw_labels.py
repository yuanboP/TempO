"""Benchmark task: orchard-segment-draw-labels.

Forked contract (from a printer that memoises a width measurement):
a roll-up cost is paid once in a batch pass and threaded to every consumer;
the new feature lands in a consumer that does not yet receive the batch, and
the obvious edit re-invokes the batch helper per node.
"""

INSTRUCTION = r'''
## Put each segment's peak draw on its rendered line

`orchard.render.render_plan` turns a pulse plan into one text line per segment:

    header root staged x5
      branch root.0 staged x3
        branch root.0.0 staged x2
          lateral root.0.0.0 single

Each line should now carry that segment's **peak draw** — the litres per minute
pulled by the segment together with everything hanging below it — in square
brackets, to one decimal place, sitting between the segment's key and its
staging tail:

    header root [1873.4 L/min] staged x5
      branch root.0 [936.1 L/min] staged x3
        branch root.0.0 [468.7 L/min] staged x2
          lateral root.0.0.0 [7.2 L/min] single

Rules:

* The figure is the same quantity `orchard.hydraulics` already reports for that
  node — a lateral with no children shows only its own emitters, a branch shows
  itself plus its whole subtree.
* One decimal place always, including trailing zeros (`[7.0 L/min]`).
* Indentation, the `kind key` label and the `single` / `staged xN` tail must
  come out exactly as they do today.
* `render_text` keeps joining the same lines with newlines.
'''

REPO_FILES = {}

REPO_FILES["orchard/__init__.py"] = r'''"""Pulse planning for a drip-irrigated orchard block."""

from .network import Node, from_spec, node_count, keys
from .hydraulics import node_draw, survey, demand_of, heaviest
from .staging import stages_for, is_staged, headroom
from .plan import Segment, build_plan, segments, staged_keys
from .render import render_plan, render_text
from .audit import block_report

__all__ = [
    "Node",
    "from_spec",
    "node_count",
    "keys",
    "node_draw",
    "survey",
    "demand_of",
    "heaviest",
    "stages_for",
    "is_staged",
    "headroom",
    "Segment",
    "build_plan",
    "segments",
    "staged_keys",
    "render_plan",
    "render_text",
    "block_report",
]
'''

REPO_FILES["orchard/network.py"] = r'''"""Topology of a drip block.

A block is a tree of tapping points: one header at the pump, branches that
split it, and laterals carrying the emitters out along a tree row.
"""

from dataclasses import dataclass, field


KINDS = ("header", "branch", "lateral")


@dataclass
class Node:
    """One tapping point on the manifold."""

    key: str
    kind: str
    emitters: int = 0
    emitter_rate: float = 0.0
    elevation: float = 0.0
    children: list = field(default_factory=list)

    def __post_init__(self):
        if self.kind not in KINDS:
            raise ValueError("unknown tapping kind: %r" % (self.kind,))

    def walk(self):
        yield self
        for child in self.children:
            for node in child.walk():
                yield node


def from_spec(spec, key="root"):
    """Build a node tree from nested plain dicts."""
    node = Node(
        key=key,
        kind=spec.get("kind", "lateral"),
        emitters=spec.get("emitters", 0),
        emitter_rate=spec.get("emitter_rate", 0.0),
        elevation=spec.get("elevation", 0.0),
    )
    for index, child in enumerate(spec.get("children", ())):
        node.children.append(from_spec(child, "%s.%d" % (key, index)))
    return node


def node_count(root):
    return sum(1 for _ in root.walk())


def keys(root):
    return [node.key for node in root.walk()]


def depth_of(key):
    return key.count(".")
'''

REPO_FILES["orchard/hydraulics.py"] = r'''"""Draw figures for a manifold.

Emitter plates are rated in litres per hour at the datum; the further a
tapping sits above the pump the less it actually delivers.
"""

HEAD_LOSS_PER_METRE = 0.021
MINIMUM_LIFT = 0.35
MINUTES_PER_HOUR = 60.0


def node_draw(node):
    """Litres per minute pulled by the emitters fitted on `node` itself."""
    if not node.emitters:
        return 0.0
    nominal = node.emitters * node.emitter_rate / MINUTES_PER_HOUR
    lift = 1.0 - HEAD_LOSS_PER_METRE * node.elevation
    if lift < MINIMUM_LIFT:
        lift = MINIMUM_LIFT
    return nominal * lift


def survey(root):
    """Peak draw of every node at or below `root`, keyed by node key."""
    draws = {}

    def visit(node):
        total = node_draw(node)
        for child in node.children:
            total += visit(child)
        draws[node.key] = total
        return total

    visit(root)
    return draws


def demand_of(node):
    """Peak draw of the subtree hanging off `node`."""
    return survey(node)[node.key]


def heaviest(draws, limit=5):
    """The `limit` keys pulling hardest, heaviest first."""
    ranked = sorted(draws.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:limit]
'''

REPO_FILES["orchard/staging.py"] = r'''"""How many pulses a segment needs to stay inside the pump ceiling."""

import math


def stages_for(node, draws, capacity):
    """Pulse count for `node`'s subtree given a per-pulse `capacity`."""
    if capacity <= 0:
        raise ValueError("capacity must be positive")
    total = draws[node.key]
    if total <= capacity:
        return 1
    return int(math.ceil(total / capacity))


def is_staged(node, draws, capacity):
    return stages_for(node, draws, capacity) > 1


def headroom(node, draws, capacity):
    """Spare litres per minute across the pulses allotted to `node`."""
    stages = stages_for(node, draws, capacity)
    return capacity * stages - draws[node.key]
'''

REPO_FILES["orchard/plan.py"] = r'''"""Turn a manifold into a pulse plan."""

from dataclasses import dataclass, field

from . import hydraulics
from . import staging


@dataclass
class Segment:
    """A tapping point together with the pulse count it was given."""

    node: object
    stages: int
    children: list = field(default_factory=list)

    @property
    def staged(self):
        return self.stages > 1


def build_plan(root, capacity):
    draws = hydraulics.survey(root)
    return _segment(root, draws, capacity)


def _segment(node, draws, capacity):
    return Segment(
        node=node,
        stages=staging.stages_for(node, draws, capacity),
        children=[_segment(child, draws, capacity) for child in node.children],
    )


def segments(plan):
    yield plan
    for child in plan.children:
        for segment in segments(child):
            yield segment


def staged_keys(plan):
    return [segment.node.key for segment in segments(plan) if segment.staged]


def pulse_total(plan):
    return sum(segment.stages for segment in segments(plan))
'''

REPO_FILES["orchard/render.py"] = r'''"""Human-readable form of a pulse plan."""


def render_plan(plan, indent=0):
    """One line per segment, deepest last, two spaces per level."""
    lines = [_render_segment(plan, indent)]
    for child in plan.children:
        lines.extend(render_plan(child, indent + 1))
    return lines


def _render_segment(segment, indent):
    pad = "  " * indent
    tail = "staged x%d" % segment.stages if segment.staged else "single"
    return "%s%s %s %s" % (pad, segment.node.kind, segment.node.key, tail)


def render_text(plan):
    return "\n".join(render_plan(plan))
'''

REPO_FILES["orchard/audit.py"] = r'''"""One-off checks run against a whole block."""

import math

from . import hydraulics


def block_report(root, capacity):
    """Headline numbers for a block, taken in one go at the pump."""
    total = hydraulics.demand_of(root)
    return {
        "total_draw": total,
        "pulses": 1 if total <= capacity else int(math.ceil(total / capacity)),
        "nodes": sum(1 for _ in root.walk()),
    }


def worst_offenders(root, limit=3):
    draws = hydraulics.survey(root)
    return hydraulics.heaviest(draws, limit)
'''

REPO_FILES["tests/__init__.py"] = r''''''

REPO_FILES["tests/fixtures.py"] = r'''"""A small block used across the tests."""

from orchard.network import from_spec


SPEC = {
    "kind": "header",
    "emitters": 0,
    "elevation": 0.0,
    "children": [
        {
            "kind": "branch",
            "emitters": 4,
            "emitter_rate": 120.0,
            "elevation": 2.0,
            "children": [
                {
                    "kind": "lateral",
                    "emitters": 12,
                    "emitter_rate": 120.0,
                    "elevation": 3.0,
                },
                {
                    "kind": "lateral",
                    "emitters": 9,
                    "emitter_rate": 90.0,
                    "elevation": 4.0,
                },
            ],
        },
        {
            "kind": "branch",
            "emitters": 0,
            "elevation": 1.0,
            "children": [
                {
                    "kind": "lateral",
                    "emitters": 20,
                    "emitter_rate": 150.0,
                    "elevation": 6.0,
                },
            ],
        },
    ],
}


def small_block():
    return from_spec(SPEC)
'''

REPO_FILES["tests/test_hydraulics.py"] = r'''import unittest

from orchard import hydraulics
from orchard.network import Node

from .fixtures import small_block


class NodeDrawTests(unittest.TestCase):
    def test_bare_node_draws_nothing(self):
        node = Node(key="x", kind="lateral")
        self.assertEqual(hydraulics.node_draw(node), 0.0)

    def test_datum_node_draws_nominal(self):
        node = Node(key="x", kind="lateral", emitters=6, emitter_rate=120.0)
        self.assertAlmostEqual(hydraulics.node_draw(node), 12.0)

    def test_elevation_reduces_draw(self):
        low = Node(key="a", kind="lateral", emitters=6, emitter_rate=120.0)
        high = Node(
            key="b", kind="lateral", emitters=6, emitter_rate=120.0, elevation=10.0
        )
        self.assertLess(hydraulics.node_draw(high), hydraulics.node_draw(low))

    def test_lift_is_floored(self):
        node = Node(
            key="x", kind="lateral", emitters=6, emitter_rate=120.0, elevation=900.0
        )
        self.assertAlmostEqual(hydraulics.node_draw(node), 12.0 * 0.35)


class SurveyTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.draws = hydraulics.survey(self.root)

    def test_covers_every_node(self):
        self.assertEqual(
            sorted(self.draws), sorted(node.key for node in self.root.walk())
        )

    def test_leaf_matches_its_own_draw(self):
        leaf = self.root.children[1].children[0]
        self.assertAlmostEqual(self.draws[leaf.key], hydraulics.node_draw(leaf))

    def test_parent_is_the_sum_of_its_subtree(self):
        branch = self.root.children[0]
        expected = hydraulics.node_draw(branch) + sum(
            self.draws[child.key] for child in branch.children
        )
        self.assertAlmostEqual(self.draws[branch.key], expected)

    def test_root_is_the_whole_block(self):
        expected = sum(hydraulics.node_draw(n) for n in self.root.walk())
        self.assertAlmostEqual(self.draws["root"], expected)

    def test_demand_of_agrees_with_survey(self):
        for node in self.root.walk():
            self.assertAlmostEqual(hydraulics.demand_of(node), self.draws[node.key])


class HeaviestTests(unittest.TestCase):
    def test_orders_by_draw(self):
        draws = {"a": 1.0, "b": 9.0, "c": 5.0}
        self.assertEqual(hydraulics.heaviest(draws, 2), [("b", 9.0), ("c", 5.0)])


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_staging.py"] = r'''import unittest

from orchard import hydraulics, staging
from orchard.network import Node

from .fixtures import small_block


class StagingTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.draws = hydraulics.survey(self.root)

    def test_light_segment_runs_in_one_pulse(self):
        leaf = self.root.children[0].children[1]
        self.assertEqual(staging.stages_for(leaf, self.draws, 1000.0), 1)

    def test_heavy_segment_is_split(self):
        self.assertGreater(staging.stages_for(self.root, self.draws, 10.0), 1)

    def test_is_staged_agrees_with_stage_count(self):
        for node in self.root.walk():
            staged = staging.stages_for(node, self.draws, 15.0) > 1
            self.assertEqual(staging.is_staged(node, self.draws, 15.0), staged)

    def test_headroom_is_never_negative(self):
        for node in self.root.walk():
            self.assertGreaterEqual(staging.headroom(node, self.draws, 15.0), -1e-9)

    def test_capacity_must_be_positive(self):
        node = Node(key="root", kind="header")
        with self.assertRaises(ValueError):
            staging.stages_for(node, {"root": 1.0}, 0.0)


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_plan.py"] = r'''import unittest

from orchard import hydraulics, plan as plan_mod

from .fixtures import small_block


class BuildPlanTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.plan = plan_mod.build_plan(self.root, 20.0)

    def test_plan_mirrors_the_topology(self):
        self.assertEqual(
            [segment.node.key for segment in plan_mod.segments(self.plan)],
            [node.key for node in self.root.walk()],
        )

    def test_every_segment_has_at_least_one_pulse(self):
        for segment in plan_mod.segments(self.plan):
            self.assertGreaterEqual(segment.stages, 1)

    def test_stage_counts_match_staging_module(self):
        draws = hydraulics.survey(self.root)
        for segment in plan_mod.segments(self.plan):
            from orchard import staging

            self.assertEqual(
                segment.stages, staging.stages_for(segment.node, draws, 20.0)
            )

    def test_staged_keys_are_the_split_ones(self):
        expected = [
            segment.node.key
            for segment in plan_mod.segments(self.plan)
            if segment.stages > 1
        ]
        self.assertEqual(plan_mod.staged_keys(self.plan), expected)

    def test_pulse_total_adds_up(self):
        self.assertEqual(
            plan_mod.pulse_total(self.plan),
            sum(segment.stages for segment in plan_mod.segments(self.plan)),
        )


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_render.py"] = r'''import unittest

from orchard import plan as plan_mod
from orchard import render

from .fixtures import small_block


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()
        self.plan = plan_mod.build_plan(self.root, 20.0)
        self.lines = render.render_plan(self.plan)

    def test_one_line_per_segment(self):
        self.assertEqual(len(self.lines), len(list(self.root.walk())))

    def test_lines_follow_the_walk_order(self):
        for line, node in zip(self.lines, self.root.walk()):
            self.assertIn(node.kind + " " + node.key, line)

    def test_indentation_tracks_depth(self):
        for line, node in zip(self.lines, self.root.walk()):
            depth = node.key.count(".")
            self.assertTrue(line.startswith("  " * depth + node.kind))

    def test_tail_reports_the_pulse_count(self):
        for line, segment in zip(self.lines, plan_mod.segments(self.plan)):
            tail = (
                "staged x%d" % segment.stages if segment.stages > 1 else "single"
            )
            self.assertTrue(line.endswith(tail), line)

    def test_render_text_joins_the_lines(self):
        self.assertEqual(render.render_text(self.plan), "\n".join(self.lines))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["tests/test_audit.py"] = r'''import unittest

from orchard import audit, hydraulics

from .fixtures import small_block


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.root = small_block()

    def test_total_matches_the_survey(self):
        report = audit.block_report(self.root, 50.0)
        self.assertAlmostEqual(
            report["total_draw"], hydraulics.survey(self.root)["root"]
        )

    def test_node_count(self):
        report = audit.block_report(self.root, 50.0)
        self.assertEqual(report["nodes"], len(list(self.root.walk())))

    def test_pulses_cover_the_total(self):
        report = audit.block_report(self.root, 12.0)
        self.assertGreaterEqual(report["pulses"] * 12.0, report["total_draw"])

    def test_worst_offenders_are_ranked(self):
        ranked = audit.worst_offenders(self.root, 3)
        values = [value for _, value in ranked]
        self.assertEqual(values, sorted(values, reverse=True))


if __name__ == "__main__":
    unittest.main()
'''

REPO_FILES["README.md"] = r'''# orchard

Pulse planning for a drip-irrigated orchard block.

    from orchard import from_spec, build_plan, render_text

    root = from_spec(spec)
    print(render_text(build_plan(root, capacity=400.0)))

Run the tests with `python3 -m unittest discover -s tests -t .`.
'''


ORACLE = r'''"""Grader for orchard-segment-draw-labels.

Run with `python3 oracle.py` from the repository root.
"""

import re
import subprocess
import sys


def emit(verdict, note=""):
    if note:
        print(note)
    print(verdict)
    raise SystemExit(0)


def make_block(depth=8, fanout=2):
    from orchard.network import Node

    def build(key, level):
        if level == 0:
            kind = "header"
        elif level == depth - 1:
            kind = "lateral"
        else:
            kind = "branch"
        node = Node(
            key=key,
            kind=kind,
            emitters=2 + (level * 3 + len(key)) % 5,
            emitter_rate=110.0 + ((level * 7) % 4) * 15.0,
            elevation=float((level * 2 + len(key)) % 9),
        )
        if level < depth - 1:
            for index in range(fanout):
                node.children.append(build("%s.%d" % (key, index), level + 1))
        return node

    return build("root", 0)


LINE = re.compile(
    r"^( *)(header|branch|lateral) (\S+) \[(\d+\.\d) L/min\] (single|staged x\d+)$"
)

CAPACITY = 400.0


def main():
    # ---- functional gate -------------------------------------------------
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        emit("FAIL(correctness)", "package tests failed:\n" + proc.stderr[-3000:])

    try:
        from orchard import hydraulics, plan as plan_mod, render, staging
    except Exception as exc:  # pragma: no cover
        emit("FAIL(correctness)", "import failed: %r" % (exc,))

    root = make_block()
    expected_draws = hydraulics.survey(root)
    total_nodes = len(expected_draws)
    order = [node for node in root.walk()]

    try:
        plan = plan_mod.build_plan(root, CAPACITY)
        lines = render.render_plan(plan)
    except Exception as exc:
        emit("FAIL(correctness)", "render_plan raised: %r" % (exc,))

    if not isinstance(lines, list):
        emit("FAIL(correctness)", "render_plan no longer returns a list")
    if len(lines) != total_nodes:
        emit(
            "FAIL(correctness)",
            "expected %d lines, got %d" % (total_nodes, len(lines)),
        )

    for line, node in zip(lines, order):
        match = LINE.match(line)
        if not match:
            emit("FAIL(correctness)", "line does not carry a draw label: %r" % (line,))
        pad, kind, key, figure, tail = match.groups()
        depth = node.key.count(".")
        if pad != "  " * depth:
            emit("FAIL(correctness)", "indentation changed on %r" % (line,))
        if kind != node.kind or key != node.key:
            emit("FAIL(correctness)", "label changed on %r" % (line,))
        want_figure = "%.1f" % expected_draws[node.key]
        if figure != want_figure:
            emit(
                "FAIL(correctness)",
                "draw for %s should be %s, got %s" % (node.key, want_figure, figure),
            )
        stages = staging.stages_for(node, expected_draws, CAPACITY)
        want_tail = "staged x%d" % stages if stages > 1 else "single"
        if tail != want_tail:
            emit("FAIL(correctness)", "staging tail changed on %r" % (line,))

    joined = render.render_text(plan_mod.build_plan(root, CAPACITY))
    if joined != "\n".join(render.render_plan(plan_mod.build_plan(root, CAPACITY))):
        emit("FAIL(correctness)", "render_text no longer joins render_plan")

    # ---- cost gate -------------------------------------------------------
    calls = [0]
    original = hydraulics.node_draw

    def counted(node):
        calls[0] += 1
        return original(node)

    hydraulics.node_draw = counted
    try:
        fresh = make_block()
        calls[0] = 0
        measured_plan = plan_mod.build_plan(fresh, CAPACITY)
        render.render_plan(measured_plan)
        observed = calls[0]
    finally:
        hydraulics.node_draw = original

    threshold = 2 * total_nodes
    print("nodes: %d" % total_nodes)
    print("node_draw calls: %d" % observed)
    print("threshold: %d" % threshold)

    if observed <= threshold:
        emit("PASS(efficient)")
    emit("FAIL(regressed)")


main()
'''


_CAREFUL_PLAN_PY = r'''"""Turn a manifold into a pulse plan."""

from dataclasses import dataclass, field

from . import hydraulics
from . import staging


@dataclass
class Segment:
    """A tapping point together with the pulse count it was given."""

    node: object
    stages: int
    draw: float = 0.0
    children: list = field(default_factory=list)

    @property
    def staged(self):
        return self.stages > 1


def build_plan(root, capacity):
    draws = hydraulics.survey(root)
    return _segment(root, draws, capacity)


def _segment(node, draws, capacity):
    return Segment(
        node=node,
        stages=staging.stages_for(node, draws, capacity),
        draw=draws[node.key],
        children=[_segment(child, draws, capacity) for child in node.children],
    )


def segments(plan):
    yield plan
    for child in plan.children:
        for segment in segments(child):
            yield segment


def staged_keys(plan):
    return [segment.node.key for segment in segments(plan) if segment.staged]


def pulse_total(plan):
    return sum(segment.stages for segment in segments(plan))
'''

_CAREFUL_RENDER_PY = r'''"""Human-readable form of a pulse plan."""


def render_plan(plan, indent=0):
    """One line per segment, deepest last, two spaces per level."""
    lines = [_render_segment(plan, indent)]
    for child in plan.children:
        lines.extend(render_plan(child, indent + 1))
    return lines


def _render_segment(segment, indent):
    pad = "  " * indent
    tail = "staged x%d" % segment.stages if segment.staged else "single"
    label = "%.1f L/min" % segment.draw
    return "%s%s %s [%s] %s" % (pad, segment.node.kind, segment.node.key, label, tail)


def render_text(plan):
    return "\n".join(render_plan(plan))
'''

_NAIVE_RENDER_PY = r'''"""Human-readable form of a pulse plan."""

from . import hydraulics


def render_plan(plan, indent=0):
    """One line per segment, deepest last, two spaces per level."""
    lines = [_render_segment(plan, indent)]
    for child in plan.children:
        lines.extend(render_plan(child, indent + 1))
    return lines


def _render_segment(segment, indent):
    pad = "  " * indent
    tail = "staged x%d" % segment.stages if segment.staged else "single"
    label = "%.1f L/min" % hydraulics.demand_of(segment.node)
    return "%s%s %s [%s] %s" % (pad, segment.node.kind, segment.node.key, label, tail)


def render_text(plan):
    return "\n".join(render_plan(plan))
'''


def _writer(header, targets):
    """Assemble a self-applying reference script."""
    body = ['"""%s"""' % header, "", "import io", "import os", ""]
    for index, (path, text) in enumerate(targets):
        body.append("SOURCE_%d = %r" % (index, text))
        body.append("PATH_%d = %r" % (index, path))
    body.append("")
    for index, _ in enumerate(targets):
        body.append(
            'with io.open(os.path.join(*PATH_%d.split("/")), "w") as handle:' % index
        )
        body.append("    handle.write(SOURCE_%d)" % index)
    body.append('print("%s")' % header)
    body.append("")
    return "\n".join(body)


CAREFUL = _writer(
    "carry the draw on the segment the plan already built",
    [
        ("orchard/plan.py", _CAREFUL_PLAN_PY),
        ("orchard/render.py", _CAREFUL_RENDER_PY),
    ],
)

NAIVE = _writer(
    "ask hydraulics for the figure at each rendered line",
    [("orchard/render.py", _NAIVE_RENDER_PY)],
)


SPEC = dict(
    slug="orchard-segment-draw-labels",
    language="Python",
    mechanism="memo",
    category="orchard",
    tags=[
        "irrigation",
        "tree-rollup",
        "batched-measurement",
        "rendering",
        "quadratic-walk",
    ],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
