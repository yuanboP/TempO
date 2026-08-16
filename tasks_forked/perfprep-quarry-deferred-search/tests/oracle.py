
"""Oracle for perfprep-quarry-deferred-search.

Functional gate: one entry per distinct term, agreeing with the package's own
single-term search; the empty list; a term that matches nothing.

Cost gate: index builds, instrumented from outside. The package defers an index per
spec and builds it once, which is what the planner already relies on.
"""

import sys
import types

THRESHOLD = 3


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    import quarry.index as index_mod
    import quarry.search as search
    import quarry.deferred as deferred
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(search, "run_all"):
    emit("FAIL(correctness)", "quarry.search.run_all is not defined")

run_all = search.run_all

CALLS = {"build": 0}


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


WORDS = ["alpha", "beta", "gamma", "delta", "epsilon", "zeta", "eta", "theta"]


def make_spec(name):
    docs = []
    for i in range(400):
        text = " ".join(WORDS[(i + k) % len(WORDS)] for k in range(6))
        docs.append((i, text + f" doc{i}"))
    return {"name": name, "documents": docs}


TERMS = WORDS + [f"doc{i}" for i in range(0, 200, 7)] + ["absent", "alpha"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(index_mod, "build_index", "build")
CALLS["build"] = 0
run_all(make_spec("cost-run"), TERMS)
observed = CALLS["build"]

# ---------------------------------------------------------------- functional gate
SPEC = make_spec("functional")
expected = {}
reference = index_mod.build_index(SPEC)
for term in TERMS:
    expected[term] = reference.lookup(term)

try:
    got = run_all(SPEC, TERMS)
except Exception as exc:
    emit("FAIL(correctness)", f"run_all raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "run_all should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} terms, got {len(got)}")
for term, want in expected.items():
    if list(got[term]) != want:
        emit("FAIL(correctness)", f"{term}: expected {want[:4]}..., got {list(got[term])[:4]}...")

if not any(expected[t] for t in expected):
    emit("FAIL(correctness)", "the workload should match something")
if not any(not expected[t] for t in expected):
    emit("FAIL(correctness)", "the workload should include a term that matches nothing")

if run_all(SPEC, []) != {}:
    emit("FAIL(correctness)", "an empty term list should give an empty dict")

print(f"NOTE index builds for {len(set(TERMS))} terms over one corpus: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
