"""Grade an implementation of depot.reports.audit_batch.

Run from the repository root:  python3 oracle.py
"""

import sys

THRESHOLD = 12

import depot.rules as rules_mod
from depot.lanes import assign_lane
from depot.parcels import Parcel
from depot.profiles import ruleset_for
from depot.yard import demo_yard
import depot.reports as reports_mod


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


DISTRICTS = ["NR2 4KK", "WV10 9AA", "LS1 1AA", "ZZ9 9ZZ", "SW1 1AA", "NR8 2BB"]
CLASSES = ["overnight", "ground", "bulk", "returns"]


def workload(n=160):
    out = []
    for i in range(n):
        out.append(
            Parcel(
                tag="w%04d" % i,
                service_class=CLASSES[i % len(CLASSES)],
                weight_g=(i * 337) % 45000,
                postcode=DISTRICTS[i % len(DISTRICTS)],
                fragile=(i % 17 == 0),
                declared_value=(i * 911) % 60000,
            )
        )
    return out


def expected_rows(yard, parcels):
    rows = []
    for parcel in parcels:
        lane, rule = assign_lane(ruleset_for(yard, parcel.service_class), parcel)
        rows.append(
            {
                "tag": parcel.tag,
                "service_class": parcel.service_class,
                "lane": lane,
                "rule": rule,
            }
        )
    return rows


audit_batch = getattr(reports_mod, "audit_batch", None)
if audit_batch is None:
    fail("correctness", "depot.reports.audit_batch is not defined")

# ---- instrumentation, from outside the package -------------------------
calls = {"n": 0}
_original = rules_mod.build_matcher


def _counting(ruleset):
    calls["n"] += 1
    return _original(ruleset)


rules_mod.build_matcher = _counting

# ---- functional gate ---------------------------------------------------
yard = demo_yard()

gate_batch = [
    Parcel("g1", "overnight", 900, "NR2 4KK"),
    Parcel("g2", "ground", 60000, "WV10 9AA"),
    Parcel("g3", "returns", 100, "LS1 1AA", declared_value=90000),
    Parcel("g4", "ground", 9000, "ZZ9 9ZZ"),
    Parcel("g5", "bulk", 300, "LS1 1AA", fragile=True),
]

try:
    got = audit_batch(yard, gate_batch)
except Exception as exc:
    fail("correctness", "audit_batch raised %r on a five-parcel batch" % (exc,))

if not isinstance(got, list):
    fail("correctness", "audit_batch returned %s, expected a list" % type(got).__name__)
if len(got) != len(gate_batch):
    fail("correctness", "audit_batch returned %d rows for %d parcels" % (len(got), len(gate_batch)))
for row in got:
    if not isinstance(row, dict):
        fail("correctness", "row is %s, expected a dict" % type(row).__name__)
    if set(row) != {"tag", "service_class", "lane", "rule"}:
        fail("correctness", "row keys were %s" % sorted(row))

want = expected_rows(yard, gate_batch)
if got != want:
    for a, b in zip(got, want):
        if a != b:
            fail("correctness", "row mismatch: got %r, expected %r" % (a, b))
    fail("correctness", "audit_batch rows did not match the expected trail")

if [r["rule"] for r in got].count(None) != 1:
    fail("correctness", "the unmatched parcel must report rule None")

try:
    if audit_batch(yard, []) != []:
        fail("correctness", "audit_batch on an empty batch must return []")
except Exception as exc:
    fail("correctness", "audit_batch raised %r on an empty batch" % (exc,))

big = workload()
want_big = expected_rows(yard, big)

# ---- measurement: first use of the workload ----------------------------
calls["n"] = 0
got_big = audit_batch(yard, big)
observed = calls["n"]

if got_big != want_big:
    fail("correctness", "audit_batch rows did not match on the %d-parcel batch" % len(big))

print("parcels in workload: %d" % len(big))
print("service classes present: %d" % len({p.service_class for p in big}))
print("observed build_matcher calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
