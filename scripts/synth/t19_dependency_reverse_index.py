"""perfprep-dependency-reverse-index -- v5.

Nothing in the graph stores backward edges. cycles.py turns them around when it
runs, which is the shape to notice: one pass over the edges answers the question for
every package at once.

The feature goes in report.py, which already answers forward questions through
`dependencies_of` -- correctly named, one call, and it walks the graph forward.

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

REPO["depgraph/cycles.py"] = '''
"""Cycle detection."""


def incoming(graph):
    """For each name, the packages that require it directly."""
    edges = {}
    for name in graph.names():
        for required in graph.get(name).requirements():
            edges.setdefault(required, []).append(name)
    return edges


def in_a_cycle(graph, name):
    """Whether a package takes part in a requirement cycle."""
    graph.get(name)
    edges = incoming(graph)
    seen = set()
    stack = list(edges.get(name, ()))
    while stack:
        current = stack.pop()
        if current == name:
            return True
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    return False


def cyclic(graph):
    """Every package that takes part in a cycle, sorted."""
    edges = incoming(graph)
    found = []
    for name in graph.names():
        seen = set()
        stack = list(edges.get(name, ()))
        while stack:
            current = stack.pop()
            if current == name:
                found.append(name)
                break
            if current in seen:
                continue
            seen.add(current)
            stack.extend(edges.get(current, ()))
    return sorted(found)
'''

REPO["depgraph/report.py"] = '''
"""Reports built on the graph."""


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


def uses(graph, name, other):
    """Whether one package requires another, directly or transitively."""
    return other in graph.dependencies_of(name)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_graph.py"] = '''
import unittest

from depgraph import Graph, UnknownPackage
from depgraph.cycles import cyclic, in_a_cycle
from depgraph.report import depth_of, leaves, uses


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


class TestReport(unittest.TestCase):
    def test_depth(self):
        self.assertEqual(depth_of(build(), "core"), 0)
        self.assertEqual(depth_of(build(), "cli"), 3)

    def test_leaves(self):
        self.assertEqual(leaves(build()), ["core", "utils"])

    def test_uses(self):
        self.assertTrue(uses(build(), "cli", "core"))
        self.assertFalse(uses(build(), "core", "cli"))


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
Add an impact report to the dependency graph.

`depgraph.report` already reports how deep a package's requirements go, which
packages require nothing, and whether one package uses another. Add a function

    impacted_by(graph, name)

that returns the names of every package which would be affected by a change to
`name` -- that is, every package that requires it directly or transitively -- as a
sorted list.

The package itself is not included. A package nothing requires gives an empty list.
A cycle must not hang the report. A name the graph has never seen raises
`depgraph.UnknownPackage`.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: turn the edges around once, then walk backwards."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = \'\'\'

def impacted_by(graph, name):
    """Every package affected by a change to this one."""
    from .cycles import incoming

    graph.get(name)
    edges = incoming(graph)
    seen = set()
    stack = list(edges.get(name, ()))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    seen.discard(name)
    return sorted(seen)
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: ask every package whether it uses the changed one."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = \'\'\'

def impacted_by(graph, name):
    """Every package affected by a change to this one."""
    graph.get(name)
    return sorted(
        other for other in graph.names() if other != name and uses(graph, other, name)
    )
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-dependency-reverse-index.

Functional gate: the impact set for every package in a layered graph, checked
against a forward closure computed here; the empty case, a cycle, and an unknown
name.

Cost gate: requirement reads, instrumented from outside.
"""

import sys

THRESHOLD = 200


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from depgraph import Graph, Package, UnknownPackage
    import depgraph.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "impacted_by"):
    emit("FAIL(correctness)", "depgraph.report.impacted_by is not defined")

impacted_by = report.impacted_by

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


def forward_closure(graph, name):
    """The transitive requirements of a package, computed here."""
    seen = set()
    stack = list(graph.packages[name]._requires)
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        if current in graph.packages:
            stack.extend(graph.packages[current]._requires)
    return seen


# ---------------------------------------------------------------- functional gate
graph = build()
expected = {
    name: sorted(other for other in graph.names()
                 if other != name and name in forward_closure(graph, other))
    for name in graph.names()
}

for name in graph.names():
    try:
        got = impacted_by(graph, name)
    except Exception as exc:
        emit("FAIL(correctness)", f"impacted_by raised {exc!r} on {name}")
    if list(got) != expected[name]:
        emit("FAIL(correctness)",
             f"{name}: expected {len(expected[name])} packages, got {len(list(got))}")

if not any(expected[n] for n in graph.names()):
    emit("FAIL(correctness)", "the workload should have packages with dependents")
if not any(expected[n] == [] for n in graph.names()):
    emit("FAIL(correctness)", "the workload should have packages with no dependents")

cyclic_graph = Graph()
cyclic_graph.add("a", ["b"])
cyclic_graph.add("b", ["a"])
cyclic_graph.add("c", ["a"])
if impacted_by(cyclic_graph, "a") != ["b", "c"]:
    emit("FAIL(correctness)", f"cycle: got {impacted_by(cyclic_graph, 'a')!r}")

try:
    impacted_by(graph, "not-a-package")
except UnknownPackage:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown name raised {exc!r}, expected UnknownPackage")
else:
    emit("FAIL(correctness)", "an unknown name should raise UnknownPackage")

# ---------------------------------------------------------------- cost gate
graph2 = build()
Package.requirements = _counting_requirements
CALLS["read"] = 0
impacted_by(graph2, "base0")
observed = CALLS["read"]
Package.requirements = _original_requirements

print(f"NOTE requirement reads for one impact query over "
      f"{len(graph2.names())} packages: {observed}")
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
