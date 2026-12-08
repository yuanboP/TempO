
import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 12
KEYS = {"account", "plan", "kwh", "band", "charge"}
PLANS = ("hearth", "cinder", "lantern")


def workload(Reading):
    out = []
    for i in range(60):
        out.append(Reading("acct-%02d" % (i % 12), PLANS[i % 3], 40 + (i * 37) % 3200))
    return out


def fail(kind, message=""):
    if message:
        print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


try:
    from meterage.cabinet import open_cabinet
    from meterage.readings import Reading
    import meterage.statements as statements
except Exception as exc:
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(statements, "statement_rows"):
    fail("correctness", "meterage.statements.statement_rows is missing")

readings = workload(Reading)
cabinet = open_cabinet()
expected = []
for reading in readings:
    table = cabinet.compiled(reading.plan_id)
    expected.append(
        {
            "account": reading.account,
            "plan": reading.plan_id,
            "kwh": reading.kwh,
            "band": table.band_for(reading.kwh),
            "charge": table.charge(reading.kwh),
        }
    )

try:
    got = list(statements.statement_rows(readings))
except Exception as exc:
    fail("correctness", "statement_rows raised %r" % (exc,))

if len(got) != len(expected):
    fail("correctness", "got %d rows, expected %d" % (len(got), len(expected)))

for index, (row, want) in enumerate(zip(got, expected)):
    if not isinstance(row, dict):
        fail("correctness", "row %d is %r, expected a dict" % (index, type(row).__name__))
    if set(row) != KEYS:
        fail("correctness", "row %d keys %r, expected %r" % (index, sorted(row), sorted(KEYS)))
    if row != want:
        fail("correctness", "row %d is %r, expected %r" % (index, row, want))

try:
    if list(statements.statement_rows([])) != []:
        fail("correctness", "empty input did not give an empty list")
except Exception as exc:
    fail("correctness", "statement_rows([]) raised %r" % (exc,))

single = list(statements.statement_rows([readings[7]]))
if single != [expected[7]]:
    fail("correctness", "single reading gave %r, expected %r" % (single, [expected[7]]))

for name in [m for m in list(sys.modules) if m == "meterage" or m.startswith("meterage.")]:
    del sys.modules[name]

from meterage import tariff as fresh_tariff
from meterage.readings import Reading as FreshReading
import meterage.statements as fresh_statements

seen = {"n": 0}
real_compile = fresh_tariff.compile_plan


def counted(plan):
    seen["n"] += 1
    return real_compile(plan)


fresh_tariff.compile_plan = counted
try:
    fresh_statements.statement_rows(workload(FreshReading))
finally:
    fresh_tariff.compile_plan = real_compile

print("compile_plan calls on first run: %d (threshold %d)" % (seen["n"], THRESHOLD))
if seen["n"] > THRESHOLD:
    print("FAIL(regressed)")
else:
    print("PASS(efficient)")
