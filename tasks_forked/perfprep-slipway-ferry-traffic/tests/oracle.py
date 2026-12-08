
"""Oracle for perfprep-slipway-ferry-traffic.

Functional gate: exactly the four keys, both passenger kinds and nothing else,
cumulative across departures, and the terminal that has recorded nothing.

Cost gate: journal steps, instrumented from outside. The totals are rolled up as each
movement is recorded and kept per kind, which is what the status page already reads.
"""

import sys

THRESHOLD = 500


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from slipway import Movement, Terminal
    import slipway.audit as audit
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(audit, "foot_passengers"):
    emit("FAIL(correctness)", "slipway.audit.foot_passengers is not defined")

foot_passengers = audit.foot_passengers

CALLS = {"step": 0}
_original_walk = Terminal.walk


def _counting_walk(self):
    for movement in _original_walk(self):
        CALLS["step"] += 1
        yield movement


KINDS = ["ferry", "foot-ferry", "freight", "tug", "service"]


def build():
    terminal = Terminal()
    for i in range(6000):
        kind = KINDS[i % 5]
        passenger = kind in ("ferry", "foot-ferry")
        # Direction must not track the kind, or one kind never departs.
        terminal.record(Movement(i, f"{kind}-{i % 90}", kind,
                                 "in" if (i // 5) % 2 == 0 else "out",
                                 (i % 300) if passenger else (i % 5),
                                 0 if passenger else 100 + i % 700))
    return terminal


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Terminal.walk = _counting_walk
CALLS["step"] = 0
foot_passengers(build())
observed = CALLS["step"]
Terminal.walk = _original_walk

# ---------------------------------------------------------------- functional gate
terminal = build()

expected = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
for movement in terminal.journal:
    if movement.kind not in ("ferry", "foot-ferry"):
        continue
    if movement.direction == "in":
        expected["arrivals"] += 1
        expected["arrived"] += movement.passengers
    else:
        expected["departures"] += 1
        expected["departed"] += movement.passengers

try:
    got = foot_passengers(terminal)
except Exception as exc:
    emit("FAIL(correctness)", f"foot_passengers raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "foot_passengers should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected keys {sorted(expected)}, got {sorted(got)}")
for key, want in expected.items():
    if got[key] != want:
        emit("FAIL(correctness)", f"{key}: expected {want}, got {got[key]}")

# The workload must carry both passenger kinds and traffic that has to be excluded,
# or the gate proves nothing.
PASSENGER = ("ferry", "foot-ferry")
kinds_seen = {m.kind for m in terminal.journal}
if not set(PASSENGER) <= kinds_seen:
    emit("FAIL(correctness)", "the workload should carry both passenger kinds")
if not (kinds_seen - set(PASSENGER)):
    emit("FAIL(correctness)", "the workload should carry traffic that must be excluded")
if not any(m.kind not in PASSENGER and m.passengers for m in terminal.journal):
    emit("FAIL(correctness)", "the excluded traffic should carry passengers")
sailed = {m.vessel for m in terminal.journal if m.kind in PASSENGER}
if not (sailed - set(terminal.alongside())):
    emit("FAIL(correctness)", "some passenger vessels should have sailed away already")

if foot_passengers(Terminal()) != {"arrivals": 0, "arrived": 0,
                                   "departures": 0, "departed": 0}:
    emit("FAIL(correctness)", "an empty terminal should report four zeroes")

print(f"NOTE journal steps over a {len(terminal)}-movement journal: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
