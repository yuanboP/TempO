"""Grading script for the sortation batch-routing task.

Run with ``python3 oracle.py`` from the repository root.  Prints the observed
count and the threshold, then exactly one verdict line.
"""

import re
import subprocess
import sys

THRESHOLD = 150

CHUTES = [
    {"code": "C1", "mask": "NL/AMS/*", "capacity": 0},
    {"code": "C2", "mask": "NL/RTM/*", "capacity": 0},
    {"code": "C3", "mask": "NL/**", "capacity": 0},
    {"code": "C4", "mask": "DE/{BER,MUC,HAM}", "capacity": 0},
    {"code": "C5", "mask": "DE/**", "capacity": 0},
    {"code": "C6", "mask": "FR/**", "capacity": 0},
    {"code": "C7", "mask": "BE/**", "capacity": 0},
    {"code": "C9", "mask": "**", "capacity": 0},
]

DIVERSIONS = [
    {"when": "NL/AMS/ZUID", "to_chute": "C9", "reason": "belt down"},
    {"when": "DE/BER/MITTE", "to_chute": "C5", "reason": "customs hold"},
    {"when": "FR/LYS/CENTRE", "to_chute": "C9", "reason": "depot request"},
    {"when": "BE/BRU/NORD", "to_chute": "C7", "reason": "night curfew"},
    {"when": "NL/RTM/HAVEN2", "to_chute": "C3", "reason": "crane works"},
    {"when": "ES/{MAD,BCN}", "to_chute": "C9", "reason": "trial lane"},
]

COUNTRIES = ["NL", "DE", "FR", "BE", "ES", "PT"]
HUBS = ["AMS", "RTM", "BER", "MUC", "LYS", "BRU", "MAD", "LIS"]


def fail(kind, message):
    print("oracle: %s" % (message,))
    print("FAIL(%s)" % (kind,))
    sys.exit(1)


def workload_parcels(Parcel, count=400):
    parcels = []
    for index in range(count):
        country = COUNTRIES[index % len(COUNTRIES)]
        hub = HUBS[(index * 3) % len(HUBS)]
        zone = "Z%02d" % (index % 17,)
        parcels.append(Parcel("P%04d" % index, "%s/%s/%s" % (country, hub, zone)))
    return parcels


# ---------------------------------------------------------------- correctness

def run_package_tests():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".", "-q"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()[-12:]
        fail("correctness", "package tests failed:\n" + "\n".join(tail))


def functional_gate():
    try:
        import sortation
        from sortation.manifest import load_plan
        from sortation.parcels import Parcel
    except Exception as exc:  # pragma: no cover - import failure
        fail("correctness", "cannot import package: %r" % (exc,))

    Assignment = getattr(sortation, "Assignment", None)
    if Assignment is None:
        Assignment = getattr(sortation.plan, "Assignment", None)
    if Assignment is None:
        fail("correctness", "Assignment is not exported")

    doc = {
        "chutes": [
            {"code": "C1", "mask": "NL/AMS/*"},
            {"code": "C2", "mask": "NL/**"},
            {"code": "C3", "mask": "DE/{BER,MUC}"},
        ],
        "diversions": [
            {"when": "NL/AMS/ZUID", "to_chute": "CX", "reason": "belt down"},
            {"when": "NL/**", "to_chute": "C2", "reason": "depot request"},
        ],
    }
    plan = load_plan(doc)
    if not hasattr(plan, "route_all"):
        fail("correctness", "SortPlan.route_all is missing")

    parcels = [
        Parcel("p1", "NL/AMS/ZUID"),
        Parcel("p2", "NL/RTM/HAVEN"),
        Parcel("p3", "DE/BER"),
        Parcel("p4", "PT/LIS"),
    ]
    try:
        got = list(plan.route_all(parcels))
    except Exception as exc:
        fail("correctness", "route_all raised %r" % (exc,))

    if len(got) != 4:
        fail("correctness", "route_all returned %d records for 4 parcels" % len(got))

    expected = [
        ("p1", "CX", "belt down"),
        ("p2", "C2", "depot request"),
        ("p3", "C3", None),
        ("p4", None, "unroutable"),
    ]
    for record, want in zip(got, expected):
        if not isinstance(record, Assignment):
            fail("correctness", "route_all returned %r, not an Assignment" % (record,))
        actual = (record.parcel_id, record.chute_code, record.reason)
        if actual != want:
            fail("correctness", "expected %r, got %r" % (want, actual))

    # a plan with no diversions must behave exactly like route()
    plain = load_plan({"chutes": doc["chutes"]})
    for parcel in parcels:
        chute = plain.route(parcel)
        record = plain.route_all([parcel])[0]
        want = (parcel.id, chute.code if chute else None,
                None if chute else "unroutable")
        actual = (record.parcel_id, record.chute_code, record.reason)
        if actual != want:
            fail("correctness", "no-diversion plan: expected %r, got %r" % (want, actual))

    if list(plan.route_all([])) != []:
        fail("correctness", "route_all([]) must be empty")


# ------------------------------------------------------------------ mechanism

def measure():
    import sortation
    from sortation.manifest import load_plan
    from sortation.parcels import Parcel

    counts = {"mask": 0, "regex": 0}

    original_compile_mask = sortation.masks.compile_mask

    def counting_compile_mask(*args, **kwargs):
        counts["mask"] += 1
        return original_compile_mask(*args, **kwargs)

    original_re_compile = re.compile

    def counting_re_compile(*args, **kwargs):
        counts["regex"] += 1
        return original_re_compile(*args, **kwargs)

    rebound = 0
    for name, module in list(sys.modules.items()):
        if name != "sortation" and not name.startswith("sortation."):
            continue
        if module is None:
            continue
        for attribute, value in list(vars(module).items()):
            if value is original_compile_mask:
                setattr(module, attribute, counting_compile_mask)
                rebound += 1
    if rebound == 0:
        fail("correctness", "compile_mask is no longer reachable in the package")
    re.compile = counting_re_compile

    try:
        parcels = workload_parcels(Parcel)
        counts["mask"] = 0
        counts["regex"] = 0
        plan = load_plan({"chutes": CHUTES, "diversions": DIVERSIONS})
        result = list(plan.route_all(parcels))
    finally:
        re.compile = original_re_compile

    if len(result) != len(parcels):
        fail("correctness", "route_all dropped parcels on the batch workload")

    return min(counts["mask"], counts["regex"]), counts


def main():
    run_package_tests()
    functional_gate()
    observed, counts = measure()
    print("mask compilations: %d (compile_mask=%d, regex builds=%d)"
          % (observed, counts["mask"], counts["regex"]))
    print("threshold: %d" % (THRESHOLD,))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
