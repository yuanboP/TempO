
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
