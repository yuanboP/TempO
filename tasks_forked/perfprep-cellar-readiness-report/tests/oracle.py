"""Grade a candidate implementation of cellar.reports.readiness_report."""

import os
import sys

sys.path.insert(0, os.getcwd())

import cellar
import cellar.book
import cellar.profiles
import cellar.reports
import cellar.summary
from cellar import CellarBook, Lot
from cellar.profiles import load_varietal_profile

THRESHOLD = 8
AS_OF = 2026

LOTS = [
    Lot("LNG-19", "nebbiolo", 2019, 20),
    Lot("LOI-21", "chenin", 2021, 20, zone="cool"),
    Lot("RHN-04", "syrah", 2004, 20),
]


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def expected_rows(bottles):
    rows = []
    for bottle in sorted(bottles, key=lambda b: b.code):
        profile = load_varietal_profile(bottle.varietal)
        held = max(0, AS_OF - bottle.vintage)
        if held < profile.min_years:
            window = "early"
        elif held > profile.max_years:
            window = "past"
        else:
            window = "ready"
        rows.append(
            {
                "code": bottle.code,
                "varietal": bottle.varietal,
                "years_stored": held,
                "window": window,
                "at_peak": held == profile.peak_years,
                "traits": list(profile.traits),
            }
        )
    return rows


# ---------------------------------------------------------------- correctness
report = getattr(cellar.reports, "readiness_report", None)
if report is None:
    fail("correctness", "cellar.reports.readiness_report is missing")

gate_lots = [
    Lot("LNG-19", "nebbiolo", 2019, 2),
    Lot("LOI-21", "chenin", 2021, 2, zone="cool"),
    Lot("RHN-04", "syrah", 2004, 2),
    Lot("CHP-24", "pinot-meunier", 2024, 1, zone="cool"),
    Lot("DOU-05", "touriga", 2005, 1),
]
gate_bottles = [bottle for lot in gate_lots for bottle in lot.bottles()]
want = expected_rows(gate_bottles)

try:
    got = report(CellarBook("gate"), gate_bottles, AS_OF)
except Exception as error:  # noqa: BLE001
    fail("correctness", "readiness_report raised %r" % (error,))

got = list(got)
if len(got) != len(want):
    fail("correctness", "expected %d rows, got %d" % (len(want), len(got)))
for index, (row, reference) in enumerate(zip(got, want)):
    if not isinstance(row, dict):
        fail("correctness", "row %d is %r, not a dict" % (index, type(row)))
    if set(row) != set(reference):
        fail("correctness", "row %d keys %r != %r" % (index, sorted(row), sorted(reference)))
    for key in reference:
        value = row[key]
        wanted = reference[key]
        if isinstance(wanted, list) and isinstance(value, (list, tuple)):
            value = list(value)
        if value != wanted:
            fail(
                "correctness",
                "row %d (%s) %s = %r, expected %r" % (index, reference["code"], key, row[key], reference[key]),
            )

# shuffled input must still come back in code order
shuffled = list(reversed(gate_bottles))
if [row["code"] for row in report(CellarBook("gate2"), shuffled, AS_OF)] != [row["code"] for row in want]:
    fail("correctness", "rows are not sorted by code")

# ------------------------------------------------------------------ behaviour
calls = {"n": 0}
real = cellar.profiles.load_varietal_profile


def counted(varietal):
    calls["n"] += 1
    return real(varietal)


for module in (cellar.profiles, cellar.book, cellar.summary, cellar.reports, cellar):
    if getattr(module, "load_varietal_profile", None) is not None:
        module.load_varietal_profile = counted

bottles = [bottle for lot in LOTS for bottle in lot.bottles()]
book = CellarBook("workload")
calls["n"] = 0
rows = cellar.reports.readiness_report(book, bottles, AS_OF)

if len(rows) != len(bottles):
    fail("correctness", "workload returned %d rows for %d bottles" % (len(rows), len(bottles)))

observed = calls["n"]
print("varietal profiles resolved: %d (threshold: %d, bottles: %d)" % (observed, THRESHOLD, len(bottles)))
if observed <= THRESHOLD:
    print("PASS(efficient)")
    raise SystemExit(0)
print("FAIL(regressed)")
raise SystemExit(1)
