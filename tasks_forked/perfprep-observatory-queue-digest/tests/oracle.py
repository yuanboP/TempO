"""Grades a queue_digest implementation. Run with python3 from the repo root."""

import sys
import traceback

sys.path.insert(0, ".")

from nocturne import catalog, reporting
from nocturne.model import Observation

THRESHOLD = 8

PLAN = [
    ("gemma-4k", "V", 300, 150),
    ("harrow-2m", "B", 600, 140),
    ("verne-cass", "R", 500, 200),
    ("gemma-4k", "U", 1200, 150),
    ("harrow-2m", "V", 30, 140),
    ("verne-cass", "V", 120, 300),
    ("gemma-4k", "Z", 300, 150),
    ("harrow-2m", "R", 300, 140),
    ("verne-cass", "U", 300, 150),
    ("gemma-4k", "B", 30, 100),
    ("gemma-4k", "R", 900, 240),
    ("harrow-2m", "I", 1201, 140),
    ("verne-cass", "V", 44, 150),
    ("gemma-4k", "V", 301, 241),
    ("harrow-2m", "B", 60, 201),
    ("verne-cass", "R", 600, 260),
    ("gemma-4k", "U", 500, 120),
    ("harrow-2m", "V", 700, 180),
    ("verne-cass", "V", 90, 90),
    ("gemma-4k", "B", 29, 110),
    ("harrow-2m", "I", 59, 110),
    ("verne-cass", "R", 601, 110),
    ("gemma-4k", "R", 450, 239),
    ("harrow-2m", "B", 1200, 200),
]

QUEUE = [
    Observation("obs-%02d" % (index + 1), instrument, band, exposure, airmass)
    for index, (instrument, band, exposure, airmass) in enumerate(PLAN)
]

REAL_COMPILE = catalog.compile_profile
KEYS = ["ident", "instrument", "band", "status", "headroom_s"]


def expected_rows(queue):
    rows = []
    for obs in queue:
        profile = REAL_COMPILE(obs.instrument)
        row = {"ident": obs.ident, "instrument": obs.instrument, "band": obs.band}
        if obs.band not in profile["bands"]:
            row["status"] = "unknown-band"
            row["headroom_s"] = None
            rows.append(row)
            continue
        floor_s, ceiling_s = profile["limits"]["exposure"]
        if obs.exposure_s > ceiling_s:
            row["status"] = "over-exposure"
        elif obs.exposure_s < floor_s:
            row["status"] = "under-exposure"
        elif obs.airmass_x100 > profile["limits"]["airmass"][1]:
            row["status"] = "over-airmass"
        else:
            row["status"] = "ok"
        row["headroom_s"] = ceiling_s - obs.exposure_s
        rows.append(row)
    return rows


def fail_correctness(message):
    print("gate: " + message)
    print("FAIL(correctness)")
    raise SystemExit(1)


def compare(got, want, label):
    if not isinstance(got, list):
        fail_correctness("%s: expected a list, got %r" % (label, type(got).__name__))
    if len(got) != len(want):
        fail_correctness("%s: expected %d rows, got %d" % (label, len(want), len(got)))
    for index, (row, reference) in enumerate(zip(got, want)):
        if not isinstance(row, dict):
            fail_correctness("%s: row %d is not a dict" % (label, index))
        if sorted(row) != sorted(KEYS):
            fail_correctness("%s: row %d has keys %r" % (label, index, sorted(row)))
        for key in KEYS:
            if row[key] != reference[key]:
                fail_correctness(
                    "%s: row %d key %r -> %r, expected %r"
                    % (label, index, key, row[key], reference[key])
                )


digest = getattr(reporting, "queue_digest", None)
if not callable(digest):
    fail_correctness("nocturne.reporting.queue_digest is missing")

calls = []


def counted(key):
    calls.append(key)
    return REAL_COMPILE(key)


catalog.compile_profile = counted
try:
    observed_rows = digest(QUEUE)
except Exception:
    catalog.compile_profile = REAL_COMPILE
    traceback.print_exc()
    fail_correctness("queue_digest raised on the night queue")
finally:
    observed = len(calls)
    catalog.compile_profile = REAL_COMPILE

compare(observed_rows, expected_rows(QUEUE), "night queue")

if digest([]) != []:
    fail_correctness("an empty queue must give an empty list")

extra = [
    Observation("solo-1", "verne-cass", "R", 45, 260),
    Observation("solo-2", "verne-cass", "B", 45, 260),
    Observation("solo-3", "harrow-2m", "I", 1200, 201),
]
compare(digest(extra), expected_rows(extra), "edge cases")

for name in ("band_coverage", "settle_budget", "throughput_table"):
    if not callable(getattr(reporting, name, None)):
        fail_correctness("existing report function %s disappeared" % name)
settle = sum(REAL_COMPILE(obs.instrument)["settle"] for obs in QUEUE)
if reporting.settle_budget(QUEUE) != settle:
    fail_correctness("settle_budget no longer agrees with the descriptors")

print("descriptor compiles on first digest: %d (threshold %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
