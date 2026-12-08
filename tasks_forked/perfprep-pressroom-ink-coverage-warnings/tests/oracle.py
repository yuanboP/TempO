"""Oracle for pressroom-ink-coverage-warnings.

Run with python3 from the repository root after the patch is in place.
"""

import subprocess
import sys

THRESHOLD = 2
FORM_COUNT = 24


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


# ---- existing suite must still pass -------------------------------------
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", "existing tests failed:\n" + proc.stdout + proc.stderr)

sys.path.insert(0, ".")

import pressroom
import pressroom.plates as plates_mod
from pressroom.jobs import build_job

job = build_job("annual", "heidel-xl8", "matte-115", FORM_COUNT)

# ---- expected warnings, derived independently of the patch --------------
reference = plates_mod.build_plate_set(job.press, job.stock)
expected_forms = []
expected_total = 0
for form in job.forms:
    flagged = []
    for unit in reference.units:
        raw = form.densities.get(unit, 0.0)
        inked = reference.apply_gain(unit, raw)
        limit = reference.coverage_limit[unit]
        if job.separations.get(unit, 0) >= 200:
            limit = round(limit * 0.9, 6)
        if inked > limit:
            flagged.append(
                "form %d: %s %.3f > %.3f" % (form.index, unit, inked, limit)
            )
    expected_forms.append(flagged)
    expected_total += len(flagged)

if expected_total == 0:
    fail("correctness", "oracle fixture produced no warnings; bad fixture")

# ---- count calibration sweeps on the first planning run -----------------
original = plates_mod.build_plate_set
calls = []


def counted(press, stock):
    calls.append(press.name)
    return original(press, stock)


plates_mod.build_plate_set = counted
for name, module in list(sys.modules.items()):
    if name.split(".")[0] == "pressroom" and module is not None:
        if getattr(module, "build_plate_set", None) is original:
            setattr(module, "build_plate_set", counted)

try:
    plan = pressroom.imposition.plan_run(job)
finally:
    observed = len(calls)
    plates_mod.build_plate_set = original
    for name, module in list(sys.modules.items()):
        if name.split(".")[0] == "pressroom" and module is not None:
            if getattr(module, "build_plate_set", None) is counted:
                setattr(module, "build_plate_set", original)

# ---- functional gate ----------------------------------------------------
if not isinstance(plan, dict):
    fail("correctness", "plan_run did not return a dict")
if plan.get("job") != "annual" or plan.get("press") != "heidel-xl8":
    fail("correctness", "plan header changed")
if len(plan.get("forms", [])) != FORM_COUNT:
    fail("correctness", "expected %d form entries" % FORM_COUNT)

for index, entry in enumerate(plan["forms"]):
    if entry.get("form") != index:
        fail("correctness", "form entries out of order at %d" % index)
    for key in ("layout", "marks", "offsets"):
        if key not in entry:
            fail("correctness", "form %d lost its %r key" % (index, key))
    if entry["marks"] != ["%s:%d" % (u, index) for u in reference.units]:
        fail("correctness", "form %d trim marks changed" % index)
    got = entry.get("ink_warnings")
    if got is None:
        fail("correctness", "form %d has no ink_warnings" % index)
    if not isinstance(got, list) or [str(x) for x in got] != expected_forms[index]:
        fail(
            "correctness",
            "form %d ink_warnings mismatch\n  expected: %r\n  got:      %r"
            % (index, expected_forms[index], got),
        )

if plan.get("warning_count") != expected_total:
    fail(
        "correctness",
        "warning_count %r, expected %r" % (plan.get("warning_count"), expected_total),
    )

# ---- efficiency ---------------------------------------------------------
print("calibration sweeps observed: %d (threshold: %d)" % (observed, THRESHOLD))
print("forms planned: %d, warnings: %d" % (FORM_COUNT, expected_total))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
