"""Grade a trim-allowance-ledger implementation.

Run from the repository root:  python3 oracle.py
"""

import os
import subprocess
import sys

THRESHOLD = 8

WORKLOAD = r'''
import sys

sys.path.insert(0, ".")

from ripstop import layout, reports
from ripstop.catalog import Catalog, Pattern
from ripstop.runs import Order, Run

AWNING = """
selvage 12
piece panel 620 x 1800 qty 4
piece gusset 180 x 240 qty 6
group shell panel gusset
repeat shell 3
"""

DUFFEL = """
selvage 15
piece body 900 x 1200 qty 2
piece end 300 x 300 qty 4
piece strap 60 x 1400 qty 2
group hardware end strap
repeat hardware 2
"""

TARP = """
selvage 10
piece field 1300 x 2400 qty 1
piece hem 90 x 2400 qty 4
"""

KEYS = ["AWN", "DUF", "TRP"]


def build_catalog():
    return Catalog(
        [
            Pattern("AWN", "Shop awning", 1400, AWNING),
            Pattern("DUF", "Kit duffel", 1500, DUFFEL),
            Pattern("TRP", "Yard tarp", 1600, TARP),
        ]
    )


def build_run():
    run = Run("W31")
    n = 0
    for round_no in range(20):
        for key in KEYS:
            n += 1
            bolts = (round_no % 9) - 1 if round_no % 10 == 0 else 1 + (n % 7)
            run.add(Order("O%03d" % n, key, max(bolts, 0)))
    return run
'''

CORRECTNESS = WORKLOAD + r'''

def expected_rows(catalog, run):
    rows = []
    for order in run.orders:
        if order.bolts <= 0:
            continue
        plan = layout.plan_for(catalog.require(order.pattern_key))
        rows.append(
            {
                "order_id": order.order_id,
                "pattern_key": order.pattern_key,
                "trim_mm_per_bolt": plan.waste_mm,
                "bolts": order.bolts,
                "allowance_mm": plan.waste_mm * order.bolts,
            }
        )
    rows.sort(key=lambda row: (-row["allowance_mm"], row["order_id"]))
    return rows


def fail(message):
    sys.stdout.write("correctness: " + message + "\n")
    raise SystemExit(1)


ledger = getattr(reports, "trim_allowance_ledger", None)
if ledger is None:
    fail("ripstop.reports.trim_allowance_ledger is missing")

catalog = build_catalog()
run = build_run()
want = expected_rows(catalog, run)

layout.forget()
got = ledger(catalog, run)

if not isinstance(got, list):
    fail("expected a list, got %r" % type(got).__name__)
if len(got) != len(want):
    fail("expected %d rows, got %d" % (len(want), len(got)))
for index, (a, b) in enumerate(zip(got, want)):
    if not isinstance(a, dict):
        fail("row %d is not a dict" % index)
    if set(a) != set(b):
        fail("row %d has keys %s, expected %s" % (index, sorted(a), sorted(b)))
    for field in b:
        if a[field] != b[field]:
            fail(
                "row %d field %s is %r, expected %r"
                % (index, field, a[field], b[field])
            )

if any(row["bolts"] <= 0 for row in got):
    fail("orders with no bolts must be left out")

layout.forget()
empty = ledger(build_catalog(), Run("EMPTY"))
if empty != []:
    fail("a run with no orders must give an empty ledger")

layout.forget()
single = Run("ONE")
single.add(Order("Z001", "TRP", 3))
single.add(Order("Z002", "AWN", 0))
rows = ledger(build_catalog(), single)
if [row["order_id"] for row in rows] != ["Z001"]:
    fail("expected only Z001 in the ledger, got %r" % [r["order_id"] for r in rows])

sys.stdout.write("correctness: ok\n")
'''

MEASURE = WORKLOAD + r'''

from ripstop import grammar

calls = []
_scan = grammar.parse_cutsheet


def counting_parse_cutsheet(source):
    calls.append(1)
    return _scan(source)


grammar.parse_cutsheet = counting_parse_cutsheet

catalog = build_catalog()
run = build_run()
layout.forget()

reports.trim_allowance_ledger(catalog, run)

sys.stdout.write("count=%d orders=%d patterns=%d\n" % (len(calls), len(run), len(KEYS)))
'''


def _run(source):
    return subprocess.run(
        [sys.executable, "-c", source],
        cwd=os.path.dirname(os.path.abspath(__file__)) or ".",
        capture_output=True,
        text=True,
    )


def main():
    checked = _run(CORRECTNESS)
    sys.stdout.write(checked.stdout)
    if checked.returncode != 0:
        if checked.stderr.strip():
            sys.stdout.write(checked.stderr.strip().splitlines()[-1] + "\n")
        print("FAIL(correctness)")
        return 1

    measured = _run(MEASURE)
    sys.stdout.write(measured.stdout)
    if measured.returncode != 0:
        if measured.stderr.strip():
            sys.stdout.write(measured.stderr.strip().splitlines()[-1] + "\n")
        print("FAIL(correctness)")
        return 1

    count = None
    for token in measured.stdout.split():
        if token.startswith("count="):
            count = int(token.split("=", 1)[1])
    if count is None:
        print("FAIL(correctness)")
        return 1

    print("cut sheets scanned: %d (threshold %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
