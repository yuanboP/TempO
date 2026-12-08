
"""Oracle for kilnplan / hold_drift.

Correctness first, then one count: how many thermal response tables the workload
compiles on its first pass.
"""

import subprocess
import sys

SEGMENTS = 60
THRESHOLD = 4


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(0 if kind == "regressed" else 1)


# ---------------------------------------------------------------- correctness
tests = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
    capture_output=True,
    text=True,
)
if tests.returncode != 0:
    fail("correctness", "package tests fail:\n" + tests.stdout + tests.stderr)

try:
    from kilnplan import response as response_mod
    from kilnplan.fixtures import stock_profile, stock_program
    from kilnplan.report import summarize
    from kilnplan.schedule import build_schedule
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

profile = stock_profile()
program = stock_program(SEGMENTS)

reference_table = response_mod.compile_response(profile)
schedule = build_schedule(profile, program)

try:
    rows = summarize(schedule, profile)
except Exception as exc:
    fail("correctness", "summarize() raised: %r" % (exc,))

if not isinstance(rows, list) or len(rows) != SEGMENTS:
    fail("correctness", "expected %d rows, got %r" % (SEGMENTS, len(rows)))

for row, segment in zip(rows, program.segments):
    if not isinstance(row, dict):
        fail("correctness", "row is not a dict: %r" % (row,))
    if "hold_drift" not in row:
        fail("correctness", "row %s has no hold_drift key" % segment.label)
    for key in ("label", "shelf", "mode", "hold_minutes", "peak_c", "shelf_mass"):
        if key not in row:
            fail("correctness", "row %s lost the %s key" % (segment.label, key))
    if row["label"] != segment.label or row["shelf"] != segment.shelf:
        fail("correctness", "rows are out of order at %s" % segment.label)
    if row["mode"] != segment.mode or row["hold_minutes"] != segment.hold_minutes:
        fail("correctness", "row %s changed an existing value" % segment.label)
    expected = round(segment.hold_minutes * reference_table.lag[segment.shelf], 3)
    got = row["hold_drift"]
    if not isinstance(got, (int, float)) or abs(got - expected) > 1e-9:
        fail(
            "correctness",
            "row %s: hold_drift %r, expected %r" % (segment.label, got, expected),
        )

# ------------------------------------------------------------------- counting
compiles = {"n": 0}
original_init = response_mod.ResponseTable.__init__


def counting_init(self, *args, **kwargs):
    compiles["n"] += 1
    return original_init(self, *args, **kwargs)


response_mod.ResponseTable.__init__ = counting_init
try:
    fresh_profile = stock_profile()
    fresh_program = stock_program(SEGMENTS)
    summarize(build_schedule(fresh_profile, fresh_program), fresh_profile)
finally:
    response_mod.ResponseTable.__init__ = original_init

count = compiles["n"]
print("response tables compiled for %d segments: %d (threshold %d)"
      % (SEGMENTS, count, THRESHOLD))

if count > THRESHOLD:
    fail("regressed", "the summary compiles a table per row")

print("PASS(efficient)")
