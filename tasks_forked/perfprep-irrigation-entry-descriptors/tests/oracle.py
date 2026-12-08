"""Grader for the entry-descriptor feature.

Run from the repository root:  python3 oracle.py
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

THRESHOLD = 8
WORKLOAD_ENTRIES = 400


def fail(reason, detail):
    print("detail: %s" % detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


# ---------------------------------------------------------------- functional
try:
    import sluice
    from sluice.labels import channel_path, service_tier
    from sluice.locator import Locator, compose
    from sluice.report import build_report
    from sluice.run import IrrigationRun
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

try:
    text = compose("h3", "north", 7, 12, "c")
    run = IrrigationRun(text, "2031-04-02T06:00", "okonkwo")
    first = run.record(20, 2.0, "opened")
    second = run.record(10, 1.0)

    expected = {"channel": "H3.NORTH/lat-7/gate-12", "district": "H3", "tier": "primary"}
    for entry in (first, second):
        for key, want in expected.items():
            if key not in entry:
                fail("correctness", "recorded entry is missing %r: %r" % (key, entry))
            if entry[key] != want:
                fail("correctness", "entry[%r] == %r, expected %r" % (key, entry[key], want))

    if run.entries[0] is not first or run.entries[1] is not second:
        fail("correctness", "record() no longer returns the stored entry")
    for key, want in expected.items():
        if run.entries[0].get(key) != want:
            fail("correctness", "stored entry lacks descriptor field %r" % (key,))

    if [e["sequence"] for e in run.entries] != [1, 2]:
        fail("correctness", "sequence numbering changed")
    if first["minutes"] != 20 or first["flow_rate"] != 2.0 or first["note"] != "opened":
        fail("correctness", "existing entry fields changed: %r" % (first,))
    if second["note"] != "":
        fail("correctness", "default note changed: %r" % (second,))
    if run.minutes_open() != 30 or run.volume() != 50.0:
        fail("correctness", "run totals changed")

    other = IrrigationRun(compose("b1", "east", 2, 3, "d"), "2031-04-02T09:00", "salas")
    tail = other.record(5, 0.5)
    if tail["channel"] != "B1.EAST/lat-2/gate-3" or tail["district"] != "B1":
        fail("correctness", "descriptor fields wrong for a second channel: %r" % (tail,))
    if tail["tier"] != "tail":
        fail("correctness", "tier wrong for the demand service class: %r" % (tail,))

    report = build_report(run)
    if report["channel"] != expected["channel"] or report["entries"] != 2:
        fail("correctness", "report changed: %r" % (report,))
except SystemExit:
    raise
except Exception as exc:  # noqa: BLE001
    fail("correctness", "functional check raised %r" % (exc,))

suite = unittest.defaultTestLoader.discover("tests", top_level_dir=".")
result = unittest.TextTestRunner(stream=open(os.devnull, "w"), verbosity=0).run(suite)
if not result.wasSuccessful():
    fail("correctness", "existing tests failed: %d errors, %d failures"
         % (len(result.errors), len(result.failures)))


# ------------------------------------------------------------- instrument
calls = {"n": 0}
original = Locator.from_text.__func__


def counted(cls, value):
    calls["n"] += 1
    return original(cls, value)


Locator.from_text = classmethod(counted)

workload_text = compose("k9", "west", 4, 21, "r")
workload = IrrigationRun(workload_text, "2031-05-11T05:30", "abiodun")
for i in range(WORKLOAD_ENTRIES):
    workload.record(1 + (i % 7), 0.5 + (i % 3) * 0.25, "tick" if i % 5 else "")

Locator.from_text = classmethod(original)

if len(workload.entries) != WORKLOAD_ENTRIES:
    fail("correctness", "workload did not record every entry")
if workload.entries[-1]["channel"] != "K9.WEST/lat-4/gate-21":
    fail("correctness", "workload entries carry the wrong channel")

observed = calls["n"]
print("locator reads during workload of %d entries: %d" % (WORKLOAD_ENTRIES, observed))
print("threshold: %d" % THRESHOLD)
if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)
print("FAIL(regressed)")
sys.exit(1)
