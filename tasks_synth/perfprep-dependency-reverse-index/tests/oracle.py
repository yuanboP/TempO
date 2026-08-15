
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
