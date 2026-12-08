"""Grade a candidate implementation of Engine.assess_text."""

import subprocess
import sys

sys.path.insert(0, ".")

THRESHOLD = 3
WORKLOAD = 40

DRAFT = """
schedule DRAFT_TEXTILES
base 9.5%
when origin in "KR|SG" rate 0.0%
when declared_value > 2500 surcharge 40.00
cap 900.00
"""

OTHER = """
schedule DRAFT_CERAMICS
base 3.0%
when fragile == "yes" surcharge 12.50
"""


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


# ---- functional gate -----------------------------------------------------

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True, text=True)
if proc.returncode != 0:
    fail("correctness", "package tests failed:\n" + proc.stdout + proc.stderr)

try:
    from tariff import Engine, grammar
    from tariff.grammar import ScheduleError
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

engine = Engine()
if not hasattr(engine, "assess_text"):
    fail("correctness", "Engine.assess_text is missing")

shipments = [
    {"origin": "US", "declared_value": 100.0},
    {"origin": "KR", "declared_value": 100.0},
    {"origin": "US", "declared_value": 4000.0},
    {"origin": "SG", "declared_value": 9000.0},
    {"origin": "CN", "declared_value": 100000.0},
    {"origin": "US", "declared_value": 0.0},
]

for shipment in shipments:
    expected = grammar.compile_source(DRAFT).apply(shipment)
    try:
        got = engine.assess_text(DRAFT, shipment)
    except Exception as exc:
        fail("correctness", "assess_text raised %r on %r" % (exc, shipment))
    if got.as_dict() != expected.as_dict():
        fail("correctness",
             "wrong assessment for %r: %r != %r"
             % (shipment, got.as_dict(), expected.as_dict()))

# distinct sources must not be confused with one another
ceramic = engine.assess_text(OTHER, {"fragile": "yes", "declared_value": 200.0})
if ceramic.as_dict() != grammar.compile_source(OTHER).apply(
        {"fragile": "yes", "declared_value": 200.0}).as_dict():
    fail("correctness", "second source assessed against the wrong program")
again = engine.assess_text(DRAFT, shipments[0])
if again.as_dict() != grammar.compile_source(DRAFT).apply(
        shipments[0]).as_dict():
    fail("correctness", "first source no longer assessed correctly")

# a source edited in place must be honoured
edited = DRAFT.replace("base 9.5%", "base 19.0%")
if engine.assess_text(edited, shipments[0]).rate != 19.0:
    fail("correctness", "edited source was not recompiled")

# bad sources still raise
try:
    engine.assess_text("base 1.0%", shipments[0])
except ScheduleError:
    pass
except Exception as exc:
    fail("correctness", "bad source raised %r, expected ScheduleError" % (exc,))
else:
    fail("correctness", "bad source did not raise")

# named schedules keep working
if engine.assess("ELECTRONICS",
                 {"declared_value": 1000, "contains_battery": "no"}).duty != 40.0:
    fail("correctness", "named assessment regressed")

# ---- cost gate -----------------------------------------------------------

counter = {"n": 0}
real_compile = grammar.compile_source


def counted(source):
    counter["n"] += 1
    return real_compile(source)


grammar.compile_source = counted
try:
    fresh = Engine()
    batch = [{"origin": "US", "declared_value": float(100 + i * 37)}
             for i in range(WORKLOAD)]
    results = [fresh.assess_text(DRAFT, row) for row in batch]
finally:
    grammar.compile_source = real_compile

if len(results) != WORKLOAD:
    fail("correctness", "workload did not complete")

observed = counter["n"]
print("schedule compilations: %d (threshold %d, workload %d)"
      % (observed, THRESHOLD, WORKLOAD))

if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
