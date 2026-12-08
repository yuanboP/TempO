"""Grade a run_digest implementation.

Functional gate first, then count how many times the package builds an
evaluator while serving one digest of one run.
"""

import sys

sys.path.insert(0, ".")

BUILD_LIMIT = 4

import assay  # noqa: E402
from assay import calibration, certificates, compiler, digest  # noqa: E402
from assay import oneshot, registry, schedules, screening, trends  # noqa: E402
from assay.bands import severity  # noqa: E402
from assay.readings import Reading  # noqa: E402
from assay.stations import Station  # noqa: E402

SCHEDULE = "estuary-2019"
STATION = Station("HK-04", "tidal", 320.0)

SLOTS = [
    ("chloride", "mg/L", 120.0, 47.0),
    ("nitrate", "mg/L", 2.0, 3.5),
    ("lead", "ug/L", 1.0, 2.75),
    ("arsenic", "ug/L", 0.5, 1.25),
]


def workload():
    readings = []
    for index in range(60):
        for analyte, unit, base, step in SLOTS:
            value = base + step * ((index * 7) % 23)
            readings.append(Reading(analyte, round(value, 4), unit, "t%03d" % index))
    return readings


def fold(verdicts):
    summary = {}
    for verdict in verdicts:
        entry = summary.get(verdict.analyte)
        if entry is None:
            entry = {"count": 0, "exceedances": 0, "worst_band": "clear"}
            summary[verdict.analyte] = entry
        entry["count"] += 1
        if verdict.exceeded:
            entry["exceedances"] += 1
        if severity(verdict.band) > severity(entry["worst_band"]):
            entry["worst_band"] = verdict.band
    return summary


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(%s)" % reason)
    raise SystemExit(1)


run_digest = getattr(digest, "run_digest", None)
if not callable(run_digest):
    fail("correctness", "assay.digest.run_digest is missing")

READINGS = workload()

# ---- functional gate -------------------------------------------------------
expected = fold(screening.screen_run(SCHEDULE, STATION, READINGS))
try:
    observed = run_digest(SCHEDULE, STATION, READINGS)
except Exception as exc:  # noqa: BLE001
    fail("correctness", "run_digest raised %r" % (exc,))

if not isinstance(observed, dict):
    fail("correctness", "expected a dict, got %r" % type(observed).__name__)
if list(observed) != list(expected):
    fail("correctness", "analyte keys %r, expected %r" % (list(observed), list(expected)))
for analyte, want in expected.items():
    got = observed[analyte]
    if not isinstance(got, dict):
        fail("correctness", "%s summary is %r" % (analyte, type(got).__name__))
    for field in ("count", "exceedances", "worst_band"):
        if field not in got:
            fail("correctness", "%s summary is missing %r" % (analyte, field))
        if got[field] != want[field]:
            fail(
                "correctness",
                "%s.%s = %r, expected %r" % (analyte, field, got[field], want[field]),
            )

if run_digest(SCHEDULE, STATION, []) != {}:
    fail("correctness", "an empty run should give back an empty dict")

single = run_digest(SCHEDULE, STATION, [Reading("nitrate", 55.0, "mg/L")])
if single != {"nitrate": {"count": 1, "exceedances": 1, "worst_band": "action"}}:
    fail("correctness", "single-reading digest was %r" % (single,))

other = run_digest("wellfield-2021", Station("BR-11", "inland", 0.0), READINGS)
if other != fold(
    screening.screen_run("wellfield-2021", Station("BR-11", "inland", 0.0), READINGS)
):
    fail("correctness", "digest disagrees with the package on wellfield-2021")

# ---- instrumentation -------------------------------------------------------
original = compiler.build_evaluator
builds = []


def counting_build_evaluator(schedule):
    builds.append(schedule.get("id"))
    return original(schedule)


for name, module in list(sys.modules.items()):
    if name != "assay" and not name.startswith("assay."):
        continue
    for attribute in list(vars(module)):
        if getattr(module, attribute, None) is original:
            setattr(module, attribute, counting_build_evaluator)

registry.forget()
del builds[:]

run_digest(SCHEDULE, STATION, READINGS)
count = len(builds)

print("readings in run: %d" % len(READINGS))
print("evaluator builds observed: %d" % count)
print("threshold: %d" % BUILD_LIMIT)

if count <= BUILD_LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    raise SystemExit(1)
