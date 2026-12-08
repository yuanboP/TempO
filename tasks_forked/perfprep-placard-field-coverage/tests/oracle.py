import os
import subprocess
import sys

ROOT = os.getcwd()
THRESHOLD = 20


def fail(tag, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % tag)
    sys.exit(1)


proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-t", ".", "-s", "tests"],
    cwd=ROOT,
    capture_output=True,
    text=True,
)
if proc.returncode != 0:
    fail("correctness", (proc.stdout + proc.stderr)[-3000:])

sys.path.insert(0, ROOT)

import placard.layout as layout_mod
import placard.registry as registry_mod
import placard.run as run_mod
import placard.stock as stock_mod

if not hasattr(run_mod, "field_coverage"):
    fail("correctness", "placard.run.field_coverage is not defined")

CODES = sorted(stock_mod.CATALOGUE)
SHEETS = {
    code: layout_mod.parse_sheet(stock_mod.CATALOGUE[code].source) for code in CODES
}


def build_run():
    plates = []
    for i in range(240):
        code = CODES[i % len(CODES)]
        values = {}
        for j, name in enumerate(SHEETS[code].declared_fields()):
            values[name] = ("value-%d" % i) if (i + j) % 3 else "   "
        plates.append({"stock": code, "values": values})
    for i in range(6):
        plates.append({"stock": "QQQ-000", "values": {"title": "orphan"}})
    return plates


def reference(run):
    tally = {}
    for plate in run:
        code = plate["stock"]
        if code not in stock_mod.CATALOGUE:
            continue
        for name in SHEETS[code].declared_fields():
            tally.setdefault(name, 0)
            if str(plate.get("values", {}).get(name, "")).strip():
                tally[name] += 1
    return {key: tally[key] for key in sorted(tally)}


workload = build_run()
expected = reference(workload)

small = [
    {"stock": "PLI-090", "values": {"title": "Kettle", "gallery": " "}},
    {"stock": "PLI-090", "values": {"gallery": "3", "credit": "Gift"}},
    {"stock": "QQQ-000", "values": {"title": "orphan"}},
]
small_expected = {"credit": 1, "gallery": 1, "maker": 0, "title": 1}

registry_mod.clear()
try:
    got_small = run_mod.field_coverage(small)
except Exception as exc:
    fail("correctness", "field_coverage raised on a small run: %r" % (exc,))
if dict(got_small) != small_expected:
    fail("correctness", "small run: expected %r, got %r" % (small_expected, got_small))
if list(got_small) != sorted(small_expected):
    fail("correctness", "small run keys are not alphabetical: %r" % (list(got_small),))

registry_mod.clear()
try:
    got = run_mod.field_coverage(workload)
except Exception as exc:
    fail("correctness", "field_coverage raised on the workload: %r" % (exc,))
if dict(got) != expected:
    fail("correctness", "workload mismatch: expected %r, got %r" % (expected, got))
if list(got) != sorted(expected):
    fail("correctness", "workload keys are not alphabetical")

try:
    run_mod.describe_run(small[:2])
    run_mod.stock_codes(small[:2])
    run_mod.column_split(small[:2])
except Exception as exc:
    fail("correctness", "existing run helpers broke: %r" % (exc,))

# measurement: cold start, first use of the workload
calls = [0]
original = layout_mod.parse_sheet


def counted(source):
    calls[0] += 1
    return original(source)


layout_mod.parse_sheet = counted
registry_mod.clear()
try:
    run_mod.field_coverage(build_run())
finally:
    layout_mod.parse_sheet = original

print("layout source reads on first field_coverage(run): %d" % calls[0])
print("threshold: %d" % THRESHOLD)

if calls[0] <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
