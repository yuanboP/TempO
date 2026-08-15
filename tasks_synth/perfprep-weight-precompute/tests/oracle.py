
"""Oracle for perfprep-weight-precompute.

Functional gate: the counts, checked against landing() draw by draw; every backend
present; the empty draw list; no backends at all.

Cost gate: table builds, instrumented from outside.
"""

import sys
import types

THRESHOLD = 10


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    import balancer.plan as plan
    import balancer.weights as weights
    from balancer.weights import Backend
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(plan, "simulate"):
    emit("FAIL(correctness)", "balancer.plan.simulate is not defined")

simulate = plan.simulate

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


def build():
    return [Backend(f"host-{i}", 1 + (i % 5)) for i in range(40)]


BACKENDS = build()
DRAWS = [(i * 37) % 5000 for i in range(500)]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
backends2 = build()
instrument(weights, "cumulative", "build")
CALLS["build"] = 0
simulate(backends2, DRAWS)
observed = CALLS["build"]

# ---------------------------------------------------------------- functional gate
expected = {backend.name: 0 for backend in BACKENDS}
for draw in DRAWS:
    expected[plan.landing(BACKENDS, draw)] += 1

try:
    got = simulate(BACKENDS, DRAWS)
except Exception as exc:
    emit("FAIL(correctness)", f"simulate raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "simulate should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", "every backend should have an entry")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if sum(got.values()) != len(DRAWS):
    emit("FAIL(correctness)", "every draw should land somewhere")
if len({name for name, n in expected.items() if n}) < 5:
    emit("FAIL(correctness)", "the workload should spread over many backends")

blank = simulate(BACKENDS, [])
if set(blank) != set(expected) or any(blank.values()):
    emit("FAIL(correctness)", "an empty draw list should give every backend zero")
if simulate([], DRAWS) != {}:
    emit("FAIL(correctness)", "no backends should give an empty dict")

print(f"NOTE table builds for {len(DRAWS)} draws over {len(backends2)} backends: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
