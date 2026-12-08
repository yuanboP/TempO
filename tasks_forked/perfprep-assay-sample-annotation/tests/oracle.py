#!/usr/bin/env python3
"""Grader. Run from the repository root: python3 oracle.py"""

import sys
import traceback

sys.path.insert(0, ".")

import platelab
import platelab.wells
import platelab.plate
import platelab.series

THRESHOLD = 4


def fail(kind, detail):
    print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


annotate = getattr(platelab.series, "annotate_samples", None)
if not callable(annotate):
    fail("correctness", "platelab.series.annotate_samples is missing")

Sample = platelab.series.Sample
build_layout = platelab.plate.build_layout

# ---------------------------------------------------------------- functional
try:
    layout = build_layout(
        "gate",
        rows=2,
        columns=3,
        reagents={"A01": "tris", "B02": "edta"},
        controls=("A03",),
    )
    given = [
        Sample("B02", 3, 1.5),
        Sample("ZZ99", 3, 9.0),
        Sample("A01", 4, 2.25),
        Sample("A01", 5, 0.0),
    ]
    expected = [
        {"code": "B02", "label": "B02", "reagent": "edta", "cycle": 3, "value": 1.5},
        {"code": "A01", "label": "A01", "reagent": "tris", "cycle": 4, "value": 2.25},
        {"code": "A01", "label": "A01", "reagent": "tris", "cycle": 5, "value": 0.0},
    ]
    got = annotate(layout, given)
except Exception:
    fail("correctness", traceback.format_exc())

if not isinstance(got, list):
    fail("correctness", "expected a list, got %r" % (type(got),))
if got != expected:
    fail("correctness", "annotate_samples returned %r\nexpected %r" % (got, expected))

try:
    if annotate(layout, []) != []:
        fail("correctness", "empty series must annotate to an empty list")
    only_unknown = annotate(layout, [Sample("QQ01", 1, 1.0)])
    if only_unknown != []:
        fail("correctness", "unknown codes must be dropped, got %r" % (only_unknown,))
    wide = build_layout("wide", rows=4, columns=6)
    wide_rows = annotate(wide, [Sample("D06", 9, -3.5), Sample("A01", 9, 1.0)])
    if wide_rows != [
        {"code": "D06", "label": "D06", "reagent": "buffer", "cycle": 9, "value": -3.5},
        {"code": "A01", "label": "A01", "reagent": "buffer", "cycle": 9, "value": 1.0},
    ]:
        fail("correctness", "wide layout annotated wrongly: %r" % (wide_rows,))
except SystemExit:
    raise
except Exception:
    fail("correctness", traceback.format_exc())

# ---------------------------------------------------------------- instrument
calls = {"n": 0}
original = platelab.wells.well_positions


def counted(layout_arg):
    calls["n"] += 1
    return original(layout_arg)


platelab.wells.well_positions = counted
try:
    work_layout = build_layout("work", rows=8, columns=12)
    codes = work_layout.codes()
    series = [
        Sample(codes[i % len(codes)], 1 + i // len(codes), float(i) / 8.0)
        for i in range(480)
    ]
    calls["n"] = 0
    try:
        produced = annotate(work_layout, series)
    except Exception:
        fail("correctness", traceback.format_exc())
finally:
    platelab.wells.well_positions = original

if len(produced) != len(series):
    fail("correctness", "workload produced %d rows, expected %d"
         % (len(produced), len(series)))

observed = calls["n"]
print("samples: %d" % len(series))
print("well_positions builds: %d" % observed)
print("threshold: <= %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
