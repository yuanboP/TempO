
"""Oracle for perfprep-lockgate-run-permits.

Functional gate: the first refusing step per request in order, None where every step
admits, the empty queue, the empty step sequence, and an unresolvable step -- including
when the queue is empty.

Cost gate: step resolutions, instrumented from outside. Declaring a gate resolves every
step once and keeps the resolved checks, which is what the admissions path already runs.
"""

import sys

THRESHOLD = 40


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from lockgate import Gate, UnknownStep
    import lockgate.inspect as inspect_mod
    import lockgate.steps as steps_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(inspect_mod, "run_permits"):
    emit("FAIL(correctness)", "lockgate.inspect.run_permits is not defined")

run_permits = inspect_mod.run_permits

CALLS = {"build": 0}
_original_build = steps_mod.build


def _counting_build(step):
    CALLS["build"] += 1
    return _original_build(step)


def instrument(on):
    """Rebind build everywhere it was imported by name."""
    import types
    target = _counting_build if on else _original_build
    steps_mod.build = target
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, "build", None) in (
                _original_build, _counting_build):
            setattr(loaded, "build", target)


steps_mod.register("signed_in", lambda r, s: r.get("user") is not None)
steps_mod.register("has_role", lambda r, s: r.get("role") in s.get("roles", ["admin"]))
steps_mod.register("fresh", lambda r, s: r.get("age", 0) <= s.get("max_age", 60))

STEPS = ["signed_in",
         ("has_role", {"roles": ["admin", "editor"]}),
         lambda r, s: r.get("id") is not None,
         ("fresh", {"max_age": 30}),
         lambda r, s: r.get("id", 0) % 97 != 0]

REQUESTS = []
for i in range(900):
    REQUESTS.append({"id": i + 1,
                     "user": None if i % 11 == 0 else f"u{i}",
                     "role": "guest" if i % 7 == 0 else "editor",
                     "age": 90 if i % 13 == 0 else 5})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(True)
CALLS["build"] = 0
run_permits(STEPS, REQUESTS)
observed = CALLS["build"]
instrument(False)

# ---------------------------------------------------------------- functional gate
gate = Gate("expected", STEPS)
expected = []
for request in REQUESTS:
    refused = None
    for check in gate.checks:
        if not check.run(request):
            refused = check.name
            break
    expected.append(refused)

try:
    got = run_permits(STEPS, REQUESTS)
except Exception as exc:
    emit("FAIL(correctness)", f"run_permits raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "run_permits should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"request {i}: expected {want!r}, got {have!r}")

if not any(v is None for v in expected):
    emit("FAIL(correctness)", "the workload should admit some requests")
if len({v for v in expected if v is not None}) < 3:
    emit("FAIL(correctness)", "the workload should be refused at several different steps")

if run_permits(STEPS, []) != []:
    emit("FAIL(correctness)", "an empty queue should give an empty list")
if run_permits([], REQUESTS[:3]) != [None, None, None]:
    emit("FAIL(correctness)", "an empty step sequence should admit everything")

for queue in (REQUESTS[:3], []):
    try:
        run_permits(["never-registered"], queue)
    except UnknownStep:
        pass
    except Exception as exc:
        emit("FAIL(correctness)", f"an unresolvable step raised {exc!r}")
    else:
        emit("FAIL(correctness)",
             f"an unresolvable step should raise UnknownStep (queue of {len(queue)})")

print(f"NOTE step resolutions for {len(STEPS)} steps over {len(REQUESTS)} requests: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
