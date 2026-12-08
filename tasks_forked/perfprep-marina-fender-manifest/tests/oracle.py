"""Grade a fender_manifest implementation."""

import sys

import marina.classes as classes
from marina.rules import clearance_for, fender_count
from marina.vessels import Vessel

THRESHOLD = 6

try:
    import marina.manifest as manifest
    fender_manifest = manifest.fender_manifest
except Exception as exc:  # pragma: no cover
    print("observed: n/a")
    print("FAIL(correctness): could not import fender_manifest: %r" % (exc,))
    sys.exit(1)


def expected_rows(vessels):
    register = classes.ClassRegister()
    rows = []
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        rows.append({
            "name": vessel.name,
            "class_code": vessel.class_code,
            "fenders": fender_count(profile, vessel),
            "min_clearance_m": clearance_for(profile, vessel),
        })
    rows.sort(key=lambda row: row["name"])
    return rows


# ---- functional gate (classes used only here) -------------------------------
GATE = [
    Vessel("Wren", "ketch-31", 9.4, 3.1, 1.7),
    Vessel("Auk", "trawler-40", 12.2, 4.0, 1.9),
    Vessel("Merlin", "ketch-31", 9.4, 3.1, 1.7),
    Vessel("Bittern", "trawler-40", 12.9, 4.3, 2.0),
]

try:
    got = fender_manifest(GATE)
except Exception as exc:
    print("observed: n/a")
    print("FAIL(correctness): fender_manifest raised %r" % (exc,))
    sys.exit(1)

want = expected_rows(GATE)
if got != want:
    print("observed: n/a")
    print("FAIL(correctness): expected %r, got %r" % (want, got))
    sys.exit(1)

if fender_manifest([]) != []:
    print("observed: n/a")
    print("FAIL(correctness): empty night list should give an empty sheet")
    sys.exit(1)

# ---- instrumented workload --------------------------------------------------
calls = {"n": 0}
_original = classes.build_profile


def _counting(code):
    calls["n"] += 1
    return _original(code)


classes.build_profile = _counting

WORKLOAD_CODES = ["sloop-24", "cat-38", "launch-52"]
workload = []
for index in range(60):
    code = WORKLOAD_CODES[index % len(WORKLOAD_CODES)]
    workload.append(Vessel("boat-%02d" % index, code, 6.0 + index * 0.25, 2.0 + index * 0.05, 1.0))

try:
    rows = fender_manifest(workload)
finally:
    classes.build_profile = _original

if rows != expected_rows(workload):
    print("observed: %d profile builds" % calls["n"])
    print("FAIL(correctness): manifest disagreed on the 60 boat night list")
    sys.exit(1)

print("observed: %d profile builds (threshold <= %d)" % (calls["n"], THRESHOLD))
if calls["n"] <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
