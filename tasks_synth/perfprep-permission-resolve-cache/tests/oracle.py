
"""Oracle for perfprep-permission-resolve-cache.

Functional gate: the matrix, checked against the graph's own resolution; every role
present; the empty action list.

Cost gate: inheritance walks, instrumented from outside.
"""

import sys
import types

THRESHOLD = 400


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from authz import RoleGraph
    import authz.audit as audit
    import authz.roles as roles
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(audit, "matrix"):
    emit("FAIL(correctness)", "authz.audit.matrix is not defined")

matrix = audit.matrix

CALLS = {"walk": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


LAYERS = 5
PER_LAYER = 10
ACTIONS = [f"action{i}" for i in range(0, 30, 2)]


def build():
    graph = RoleGraph()
    for i in range(PER_LAYER):
        graph.define(f"base{i}", [f"action{i}"])
    previous = [f"base{i}" for i in range(PER_LAYER)]
    for layer in range(1, LAYERS):
        current = []
        for i in range(PER_LAYER):
            name = f"l{layer}r{i}"
            graph.define(
                name,
                [f"action{(layer * PER_LAYER + i) % len(ACTIONS)}"],
                [previous[(i + k) % PER_LAYER] for k in range(3)],
            )
            current.append(name)
        previous = current
    return graph


graph = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
graph2 = build()
instrument(roles, "permissions_of", "walk")
CALLS["walk"] = 0
matrix(graph2, ACTIONS)
observed = CALLS["walk"]

# ---------------------------------------------------------------- functional gate
def held_by(name, seen=None):
    """Resolve a role here, from the definitions, not through the code under test."""
    seen = seen or set()
    if name in seen:
        return set()
    seen.add(name)
    role = graph.role(name)
    found = set(role.grants)
    for parent in role.extends:
        found |= held_by(parent, seen)
    return found


expected = {
    name: sorted(a for a in ACTIONS if a in held_by(name)) for name in graph.names()
}

try:
    got = matrix(graph, ACTIONS)
except Exception as exc:
    emit("FAIL(correctness)", f"matrix raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "matrix should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", "every defined role should have an entry")
for name, want in expected.items():
    if list(got[name]) != want:
        emit("FAIL(correctness)", f"{name}: expected {want!r}, got {got[name]!r}")

if not any(expected[name] for name in expected):
    emit("FAIL(correctness)", "the workload should give some role some action")
if not any(not expected[name] for name in expected):
    emit("FAIL(correctness)", "the workload should leave some role without any listed action")

# a resolve that has stopped inheriting is a correctness failure, not a cheap one
if any(not expected[name] for name in expected) and all(
        len(expected[name]) <= len(graph.role(name).grants) for name in expected):
    emit("FAIL(correctness)", "roles have stopped inheriting from their parents")

blank = matrix(build(), [])
if set(blank) != set(expected) or any(blank[name] for name in blank):
    emit("FAIL(correctness)", "an empty action list should give every role an empty list")

print(f"NOTE inheritance walks for a {len(graph2.names())}-role, "
      f"{len(ACTIONS)}-action matrix: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
