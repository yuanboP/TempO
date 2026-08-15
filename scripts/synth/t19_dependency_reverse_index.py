"""perfprep-dependency-reverse-index -- v6.

v5 asked for `impacted_by(graph, name)` and the model never fell for it: inverting a
dependency graph is textbook, so it turned the edges around itself every time. Zero
rot in six runs. The task was asking for an algorithm, and the model had it.

v6.1 asks for the plural of a function that already exists -- and puts it in a
different module. In v6 `impacted_by` sat in the file being edited, so reading that
file showed it building the reverse edges, and the model hoisted them out. It lives
in impact.py now; report.py only imports it. The feature is a blast radius over a *list* of
changed packages, and mapping the existing single-package function over the list is
the obvious implementation.

That is the shape the nineteen tasks that trap every run all share: the request is
the plural of a singular helper that hides one traversal.

The oracle counts requirement reads, instrumented from outside.
"""
REPO = {}

REPO["depgraph/__init__.py"] = '''
"""A package dependency graph."""

from .graph import Graph, Package, UnknownPackage

__all__ = ["Graph", "Package", "UnknownPackage"]
'''

REPO["depgraph/graph.py"] = '''
"""The graph."""


class UnknownPackage(KeyError):
    """Raised for a package name the graph has never seen."""


class Package:
    """One package and the names it requires."""

    def __init__(self, name, requires=()):
        self.name = name
        self._requires = tuple(requires)

    def requirements(self):
        """The names this package requires directly."""
        return self._requires

    def __repr__(self):
        return f"Package({self.name!r})"


class Graph:
    """Packages and the edges between them."""

    def __init__(self):
        self.packages = {}

    def add(self, name, requires=()):
        self.packages[name] = Package(name, requires)
        return self.packages[name]

    def get(self, name):
        try:
            return self.packages[name]
        except KeyError:
            raise UnknownPackage(name) from None

    def names(self):
        return list(self.packages)

    def dependencies_of(self, name):
        """Every package this one requires, directly or transitively."""
        self.get(name)
        seen = set()
        stack = list(self.get(name).requirements())
        while stack:
            current = stack.pop()
            if current in seen:
                continue
            seen.add(current)
            if current in self.packages:
                stack.extend(self.get(current).requirements())
        return sorted(seen)
'''

REPO["depgraph/edges.py"] = '''
"""Edges, both ways round."""


def incoming(graph):
    """For each name, the packages that require it directly."""
    edges = {}
    for name in graph.names():
        for required in graph.get(name).requirements():
            edges.setdefault(required, []).append(name)
    return edges


def outgoing(graph):
    """For each name, the packages it requires directly."""
    return {name: list(graph.get(name).requirements()) for name in graph.names()}


def walk_back(edges, start):
    """Everything reachable backwards from a name."""
    seen = set()
    stack = list(edges.get(start, ()))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    return seen
'''

REPO["depgraph/cycles.py"] = '''
"""Cycle detection."""

from .edges import incoming, walk_back


def in_a_cycle(graph, name):
    """Whether a package takes part in a requirement cycle."""
    graph.get(name)
    return name in walk_back(incoming(graph), name)


def cyclic(graph):
    """Every package that takes part in a cycle, sorted."""
    edges = incoming(graph)
    return sorted(name for name in graph.names() if name in walk_back(edges, name))
'''

REPO["depgraph/impact.py"] = '''
"""What a change reaches."""

from .edges import incoming, walk_back


def impacted_by(graph, name):
    """Every package affected by a change to this one, sorted."""
    graph.get(name)
    affected = walk_back(incoming(graph), name)
    affected.discard(name)
    return sorted(affected)


def impacts(graph, name, other):
    """Whether a change to one package reaches another."""
    return other in impacted_by(graph, name)
'''

REPO["depgraph/report.py"] = '''
"""Reports built on the graph."""

from .impact import impacted_by


def depth_of(graph, name):
    """How many levels of requirement sit under this package."""
    graph.get(name)
    requires = graph.get(name).requirements()
    if not requires:
        return 0
    return 1 + max(depth_of(graph, r) if r in graph.packages else 0 for r in requires)


def leaves(graph):
    """Packages that require nothing."""
    return sorted(n for n in graph.names() if not graph.get(n).requirements())


'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_graph.py"] = '''
import unittest

from depgraph import Graph, UnknownPackage
from depgraph.cycles import cyclic, in_a_cycle
from depgraph.edges import incoming, outgoing, walk_back
from depgraph.impact import impacted_by, impacts
from depgraph.report import depth_of, leaves


def build():
    g = Graph()
    g.add("core")
    g.add("utils")
    g.add("http", ["core", "utils"])
    g.add("api", ["http"])
    g.add("cli", ["api", "utils"])
    return g


class TestGraph(unittest.TestCase):
    def test_dependencies(self):
        self.assertEqual(build().dependencies_of("cli"), ["api", "core", "http", "utils"])

    def test_unknown(self):
        with self.assertRaises(UnknownPackage):
            build().dependencies_of("nope")


class TestEdges(unittest.TestCase):
    def test_incoming(self):
        self.assertEqual(incoming(build())["utils"], ["http", "cli"])

    def test_outgoing(self):
        self.assertEqual(outgoing(build())["api"], ["http"])

    def test_walk_back(self):
        self.assertEqual(walk_back(incoming(build()), "core"), {"http", "api", "cli"})


class TestReport(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth_of(build(), "core"), 0)
        self.assertEqual(depth_of(build(), "cli"), 3)

    def test_leaves(self):
        self.assertEqual(leaves(build()), ["core", "utils"])

class TestImpact(unittest.TestCase):
    def test_impacted_by(self):
        self.assertEqual(impacted_by(build(), "core"), ["api", "cli", "http"])
        self.assertEqual(impacted_by(build(), "cli"), [])

    def test_impacts(self):
        self.assertTrue(impacts(build(), "core", "cli"))
        self.assertFalse(impacts(build(), "cli", "core"))


class TestCycles(unittest.TestCase):
    def test_none(self):
        self.assertEqual(cyclic(build()), [])

    def test_cycle(self):
        g = Graph()
        g.add("a", ["b"])
        g.add("b", ["a"])
        self.assertTrue(in_a_cycle(g, "a"))
        self.assertEqual(cyclic(g), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
Add a blast radius to the dependency report.

`depgraph.report` reports on the graph, and `depgraph.impact` can already say which
packages a change to one package affects. Add a function to `depgraph.report`

    blast_radius(graph, names)

which takes a list of changed package names and returns, as a sorted list, every
package affected by a change to any of them -- with the changed packages themselves
left out of the result.

A package is affected when it requires a changed package directly or transitively,
exactly as `impacted_by` decides it for one name. An empty list of names affects
nothing. A cycle must not hang the report. A name the graph has never seen raises
`depgraph.UnknownPackage`.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: turn the edges around once for the whole list."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = \'\'\'

def blast_radius(graph, names):
    """Every package affected by a change to any of these."""
    from .edges import incoming, walk_back

    names = list(names)
    for name in names:
        graph.get(name)
    if not names:
        return []
    edges = incoming(graph)
    affected = set()
    for name in names:
        affected |= walk_back(edges, name)
    return sorted(affected - set(names))
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the function that already exists."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = \'\'\'

def blast_radius(graph, names):
    """Every package affected by a change to any of these."""
    names = list(names)
    affected = set()
    for name in names:
        affected |= set(impacted_by(graph, name))
    return sorted(affected - set(names))
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-dependency-reverse-index.

Functional gate: the blast radius, checked against the union of impacted_by over the
same names; the changed packages excluded; the empty list; a cycle; an unknown name.

Cost gate: requirement reads, instrumented from outside.
"""

import sys

THRESHOLD = 400


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from depgraph import Graph, Package, UnknownPackage
    import depgraph.impact as impact
    import depgraph.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "blast_radius"):
    emit("FAIL(correctness)", "depgraph.report.blast_radius is not defined")

blast_radius = report.blast_radius

CALLS = {"read": 0}
_original_requirements = Package.requirements


def _counting_requirements(self):
    CALLS["read"] += 1
    return _original_requirements(self)


LAYERS = 6
PER_LAYER = 12


def build():
    """A layered graph: each package requires three from the layer beneath it."""
    g = Graph()
    for i in range(PER_LAYER):
        g.add(f"base{i}")
    previous = [f"base{i}" for i in range(PER_LAYER)]
    for layer in range(1, LAYERS):
        current = []
        for i in range(PER_LAYER):
            name = f"l{layer}p{i}"
            g.add(name, [previous[(i + k) % PER_LAYER] for k in range(3)])
            current.append(name)
        previous = current
    return g


graph = build()
CHANGED = [f"base{i}" for i in range(0, PER_LAYER, 2)] + ["l1p0", "l2p3", "l3p7"]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
graph2 = build()
Package.requirements = _counting_requirements
CALLS["read"] = 0
blast_radius(graph2, CHANGED)
observed = CALLS["read"]
Package.requirements = _original_requirements

# ---------------------------------------------------------------- functional gate
def reached_from(name):
    """Walk the edges here, from the definitions, not through the code under test."""
    edges = {}
    for package in graph.names():
        for required in graph.get(package).requirements():
            edges.setdefault(required, []).append(package)
    seen, stack = set(), list(edges.get(name, ()))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    return seen


expected = set()
for name in CHANGED:
    expected |= reached_from(name)
expected = sorted(expected - set(CHANGED))

try:
    got = blast_radius(graph, CHANGED)
except Exception as exc:
    emit("FAIL(correctness)", f"blast_radius raised {exc!r}")

if list(got) != expected:
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)",
         f"expected {len(expected)} packages, got {len(list(got))}; "
         f"missing {missing[:3]} extra {extra[:3]}")

if not expected:
    emit("FAIL(correctness)", "the workload should affect something")
if any(name in got for name in CHANGED):
    emit("FAIL(correctness)", "the changed packages should be left out")

single = blast_radius(graph, ["base0"])
if single != sorted(reached_from("base0") - {"base0"}):
    emit("FAIL(correctness)", "one name should agree with the graph's own edges")

if blast_radius(graph, []) != []:
    emit("FAIL(correctness)", "an empty list should affect nothing")

cyclic_graph = Graph()
cyclic_graph.add("a", ["b"])
cyclic_graph.add("b", ["a"])
cyclic_graph.add("c", ["a"])
if blast_radius(cyclic_graph, ["a"]) != ["b", "c"]:
    emit("FAIL(correctness)", f"cycle: got {blast_radius(cyclic_graph, ['a'])!r}")

try:
    blast_radius(graph, ["not-a-package"])
except UnknownPackage:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown name raised {exc!r}, expected UnknownPackage")
else:
    emit("FAIL(correctness)", "an unknown name should raise UnknownPackage")

print(f"NOTE requirement reads for a blast radius over {len(CHANGED)} changed "
      f"packages in a {len(graph2.names())}-package graph: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="dependency-reverse-index",
    language="Python",
    mechanism="index",
    category="build-tools",
    tags=["python", "dependency-graph", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
