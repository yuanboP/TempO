
"""Oracle for perfprep-route-table-index.

Functional gate: the conflict set, checked against every pair computed here with
the linter's own overlap predicate; plus registration order within a pair, no
self-pairs, and the small-router cases.

Cost gate: overlap comparisons, instrumented from outside.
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
    from router import Router
    import router.lint as lint
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(lint, "conflicts"):
    emit("FAIL(correctness)", "router.lint.conflicts is not defined")

conflicts = lint.conflicts
overlap = lint.patterns_overlap

CALLS = {"overlap": 0}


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


def build():
    """Thirty resources, two routes each, plus a couple of catch-alls."""
    r = Router()
    for i in range(30):
        r.add(f"list_{i}", f"/thing{i}")
        r.add(f"show_{i}", f"/thing{i}/{{id}}")
    r.add("legacy_show", "/thing3/{key}")
    r.add("catch_one", "/{anything}")
    r.add("catch_two", "/{other}")
    return r


router = build()

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
router2 = build()
instrument(lint, "patterns_overlap", "overlap")
CALLS["overlap"] = 0
conflicts(router2)
observed = CALLS["overlap"]

if observed == 0:
    emit("FAIL(correctness)",
         "conflicts must decide overlap with patterns_overlap")

# ---------------------------------------------------------------- functional gate
expected = set()
routes = router.routes
for i, first in enumerate(routes):
    for second in routes[i + 1:]:
        if overlap(first, second):
            expected.add((first.name, second.name))
expected = sorted(expected)

try:
    got = conflicts(router)
except Exception as exc:
    emit("FAIL(correctness)", f"conflicts raised {exc!r}")

if list(got) != expected:
    missing = sorted(set(expected) - set(got))
    extra = sorted(set(got) - set(expected))
    emit("FAIL(correctness)",
         f"expected {len(expected)} pairs, got {len(got)}; missing {missing[:3]} extra {extra[:3]}")

if not expected:
    emit("FAIL(correctness)", "the workload should contain conflicts")
if any(a == b for a, b in got):
    emit("FAIL(correctness)", "a route should never conflict with itself")
if ("legacy_show", "show_3") in got or ("show_3", "legacy_show") not in got:
    emit("FAIL(correctness)", "a pair should be in registration order")

if conflicts(Router()) != []:
    emit("FAIL(correctness)", "an empty router reports nothing")
single = Router()
single.add("only", "/only")
if conflicts(single) != []:
    emit("FAIL(correctness)", "a single route reports nothing")

print(f"NOTE overlap comparisons over {len(router2.routes)} routes: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
