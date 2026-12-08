"Grade sortline.reports.chute_ledger: correctness first, then cost."

import sys

sys.path.insert(0, ".")

from sortline import Parcel, Rule, RuleChain, Consignment
from sortline import rules as rules_mod
from sortline import reports

CHAIN = RuleChain(
    rules=(
        Rule("N", "NORTH"),
        Rule("NW", "NWEST"),
        Rule("S", "SOUTH"),
        Rule("SE12", "SEAST"),
        Rule("E", "EAST"),
    ),
    fallback="MANUAL",
)

TAGS = ["N-11", "NW 04", "S/22", "SE12", "E.07", "NW-19"]

ROWS = 400
THRESHOLD = 60


def wave(count):
    parcels = []
    for i in range(count):
        parcels.append(
            Parcel(
                parcel_id="P%04d" % i,
                route_tag=TAGS[i % len(TAGS)],
                weight_g=100 + (i * 37) % 900,
                service="STD" if i % 3 else "EXP",
                oversize=(i % 17 == 0),
            )
        )
    return parcels


def expected_ledger(parcels):
    running = {}
    out = []
    for parcel in parcels:
        chute = rules_mod.evaluate_chute(parcel.route_tag, CHAIN)
        place = running.get(chute, 0) + 1
        running[chute] = place
        out.append((parcel.parcel_id, chute, place))
    return out


def fail(reason, detail):
    print("detail: " + detail)
    print("FAIL(" + reason + ")")
    sys.exit(1)


# ---- functional gate ------------------------------------------------------

ledger = getattr(reports, "chute_ledger", None)
if not callable(ledger):
    fail("correctness", "sortline.reports.chute_ledger is missing")

try:
    empty = ledger(Consignment("W0", [], CHAIN))
except Exception as exc:
    fail("correctness", "chute_ledger raised on an empty consignment: %r" % (exc,))
if list(empty) != []:
    fail("correctness", "empty consignment gave %r" % (empty,))

for size in (1, 7, 48, 137):
    parcels = wave(size)
    try:
        got = ledger(Consignment("W", parcels, CHAIN))
    except Exception as exc:
        fail("correctness", "chute_ledger raised on %d parcels: %r" % (size, exc))
    got = [tuple(row) for row in got]
    want = expected_ledger(parcels)
    if got != want:
        for i, (g, w) in enumerate(zip(got, want)):
            if g != w:
                fail(
                    "correctness",
                    "size %d row %d: got %r want %r" % (size, i, g, w),
                )
        fail(
            "correctness",
            "size %d: got %d rows, want %d" % (size, len(got), len(want)),
        )

# a wave where two distinct tags share one chute must share one running count
shared = [
    Parcel("A", "NW 04", 100),
    Parcel("B", "NW-04", 100),
    Parcel("C", "S/22", 100),
]
if [tuple(r) for r in ledger(Consignment("W", shared, CHAIN))] != expected_ledger(shared):
    fail("correctness", "distinct tags feeding one chute do not share a running count")

# other reports must still work
probe = Consignment("W", wave(48), CHAIN)
if sum(reports.count_by_chute(probe).values()) != 48:
    fail("correctness", "count_by_chute was disturbed")
if sum(reports.weight_by_chute(probe).values()) != sum(p.weight_g for p in probe.parcels):
    fail("correctness", "weight_by_chute was disturbed")

# ---- cost gate ------------------------------------------------------------

calls = {"n": 0}
original = rules_mod.evaluate_chute


def counted(route_tag, chain):
    calls["n"] += 1
    return original(route_tag, chain)


rules_mod.evaluate_chute = counted
try:
    workload = Consignment("WBIG", wave(ROWS), CHAIN)
    result = ledger(workload)
finally:
    rules_mod.evaluate_chute = original

if len(list(result)) != ROWS:
    fail("correctness", "workload ledger had %d rows, want %d" % (len(list(result)), ROWS))

observed = calls["n"]
print("rows: %d" % ROWS)
print("distinct route tags: %d" % len(TAGS))
print("evaluate_chute calls: %d" % observed)
print("threshold: %d" % THRESHOLD)

if observed <= THRESHOLD:
    print("PASS(efficient)")
    sys.exit(0)

print("FAIL(regressed)")
sys.exit(1)
