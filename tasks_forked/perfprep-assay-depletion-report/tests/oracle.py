#!/usr/bin/env python3
"""Grade benchtop.reagents.depletion_report.

Functional gate first, then one instrumented run of the workload.
"""

import sys

sys.path.insert(0, ".")

MAX_EXCHANGES = 4

REAGENTS = ("lysate", "buffer", "tracer")
NOMINAL_BY_ROW = (200.0, 150.0, 100.0, 250.0)
DRAW_PER_COUNT = 0.0025
LOW_FRACTION = 0.2


def verdict(tag, note=""):
    if note:
        print(note)
    print(tag)
    sys.exit(0 if tag == "PASS(efficient)" else 1)


try:
    import benchtop.link as link_module
    from benchtop.plate import Plate, Well
    from benchtop.registers import status_address, well_address
    import benchtop.reagents as reagents
except Exception as exc:  # pragma: no cover
    verdict("FAIL(correctness)", "import failed: %r" % (exc,))

if not hasattr(reagents, "depletion_report"):
    verdict("FAIL(correctness)", "benchtop.reagents.depletion_report is missing")


def build(rows, cols):
    wells = []
    for row in range(rows):
        for col in range(cols):
            wells.append(Well(
                "%s%d" % ("ABCDEFGH"[row], col + 1),
                row, col,
                REAGENTS[(row + col) % len(REAGENTS)],
                NOMINAL_BY_ROW[row % len(NOMINAL_BY_ROW)],
            ))
    plate = Plate("bench", wells)
    cells = {}
    for index, well in enumerate(plate.wells):
        cells[well_address(well.row, well.col)] = 1000 + index * 3500
    for index in range(8):
        cells[status_address(index)] = 1 if index == 0 else 0
    return plate, link_module.InstrumentLink(cells)


def expected_for(plate, link):
    want = {}
    for index, well in enumerate(plate.wells):
        counts = 1000 + index * 3500
        remaining = round(well.nominal_uL - round(counts * DRAW_PER_COUNT, 4), 4)
        if remaining <= 0.0:
            state = "empty"
        elif remaining < well.nominal_uL * LOW_FRACTION:
            state = "low"
        else:
            state = "ok"
        want[well.well_id] = {"remaining_uL": remaining, "state": state}
    return want


# ---- functional gate -------------------------------------------------------

for rows, cols in ((4, 6), (2, 3), (1, 1)):
    plate, link = build(rows, cols)
    want = expected_for(plate, link)
    try:
        got = reagents.depletion_report(link, plate)
    except Exception as exc:
        verdict("FAIL(correctness)", "depletion_report raised on %dx%d: %r" % (rows, cols, exc))
    if not isinstance(got, dict):
        verdict("FAIL(correctness)", "expected a dict, got %r" % type(got).__name__)
    if sorted(got) != sorted(want):
        verdict("FAIL(correctness)", "well ids differ on %dx%d plate" % (rows, cols))
    for well_id in want:
        if got[well_id] != want[well_id]:
            verdict("FAIL(correctness)", "well %s: expected %r, got %r"
                    % (well_id, want[well_id], got[well_id]))

plate, link = build(4, 6)
states = set(row["state"] for row in reagents.depletion_report(link, plate).values())
if not {"ok", "low", "empty"} <= states:
    verdict("FAIL(correctness)", "state buckets not exercised: %r" % (sorted(states),))

# existing behaviour must survive
from benchtop.survey import plate_snapshot
from benchtop.diagnostics import recheck_well

plate, link = build(4, 6)
snap = plate_snapshot(link, plate)
if len(snap) != len(plate) or snap["A1"] != 0.1:
    verdict("FAIL(correctness)", "plate_snapshot no longer behaves")
if recheck_well(link, plate, "A2") != 0.45:
    verdict("FAIL(correctness)", "recheck_well no longer behaves")

# ---- cost gate -------------------------------------------------------------

original_exchange = link_module.InstrumentLink.exchange
tally = {"n": 0}


def counting_exchange(self, frame):
    tally["n"] += 1
    return original_exchange(self, frame)


link_module.InstrumentLink.exchange = counting_exchange

plate, link = build(4, 6)
tally["n"] = 0
try:
    reagents.depletion_report(link, plate)
finally:
    link_module.InstrumentLink.exchange = original_exchange

observed = tally["n"]
print("wells on plate: %d" % len(plate))
print("head exchanges on first report: %d (threshold: <= %d)" % (observed, MAX_EXCHANGES))

if observed <= MAX_EXCHANGES:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
