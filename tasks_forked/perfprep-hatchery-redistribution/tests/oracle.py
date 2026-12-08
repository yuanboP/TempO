"""Grades an implementation of alevin.redistribution.apply_redistribution."""

import sys
import traceback

sys.path.insert(0, ".")

LIMIT = 12


def fail(kind, message):
    print("reason: %s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


try:
    import alevin.transport as transport
    from alevin.facility import Facility, Hall, Tank, journal_book
    from alevin.ledger import StockLedger
    from alevin import redistribution as rd
except Exception:
    traceback.print_exc()
    fail("correctness", "the package does not import")

apply_redistribution = getattr(rd, "apply_redistribution", None)
if apply_redistribution is None:
    fail("correctness", "alevin.redistribution.apply_redistribution is missing")

HALLS = ["north", "south", "weir"]


def build_site():
    facility = Facility("Braewood", halls=[Hall(h, h.title()) for h in HALLS])
    for hall in HALLS:
        for index in range(8):
            facility.add_tank(
                Tank(
                    "%s-%02d" % (hall[:1].upper(), index + 1),
                    hall,
                    5000,
                    population=2000,
                    cohort="%s-24" % hall,
                )
            )
    return facility


def build_plan():
    moves = []
    for i in range(60):
        source_hall = HALLS[i % 3]
        destination_hall = HALLS[(i + 1) % 3]
        source = "%s-%02d" % (source_hall[:1].upper(), (i % 8) + 1)
        destination = "%s-%02d" % (destination_hall[:1].upper(), ((i + 3) % 8) + 1)
        moves.append(rd.Move("%s-24" % source_hall, source, destination, 10 + (i % 4)))
    return rd.RedistributionPlan(moves, note="oracle")


facility = build_site()
plan = build_plan()
ledger = StockLedger()
before = {t.code: t.population for t in facility.tanks()}

rounds = {"n": 0}
original_push = transport.Conduit.push


def counting_push(self, book, frames):
    rounds["n"] += 1
    return original_push(self, book, frames)


transport.Conduit.push = counting_push

try:
    report = apply_redistribution(ledger, facility, plan, "rhona")
except Exception:
    traceback.print_exc()
    fail("correctness", "apply_redistribution raised on a valid plan")

observed = rounds["n"]

# ---- functional gate -------------------------------------------------------
for attribute in ("moves", "receipts", "net"):
    if not hasattr(report, attribute):
        fail("correctness", "the report has no .%s" % attribute)

if list(report.moves) != list(plan.moves):
    fail("correctness", "report.moves does not match the plan in order")

receipts = list(report.receipts)
if len(receipts) != len(plan.moves):
    fail("correctness", "expected %d receipts, got %d" % (len(plan.moves), len(receipts)))
if any(r is None for r in receipts):
    fail("correctness", "some moves came back without a receipt")
if len({r.seq for r in receipts}) != len(receipts):
    fail("correctness", "receipts are not distinct")

for move, receipt in zip(plan.moves, receipts):
    expected = journal_book(facility.tank(move.destination).hall)
    if receipt.book != expected:
        fail(
            "correctness",
            "receipt for %s -> %s carries book %s, expected %s"
            % (move.source, move.destination, receipt.book, expected),
        )

expected_net = {}
for move in plan.moves:
    expected_net[move.source] = expected_net.get(move.source, 0) - move.count
    expected_net[move.destination] = expected_net.get(move.destination, 0) + move.count
if {k: v for k, v in report.net.items() if v} != {k: v for k, v in expected_net.items() if v}:
    fail("correctness", "report.net does not describe the plan")

for code, was in before.items():
    want = was + expected_net.get(code, 0)
    if facility.tank(code).population != want:
        fail(
            "correctness",
            "tank %s holds %d, expected %d" % (code, facility.tank(code).population, want),
        )

entries = ledger.entries()
if len(entries) != len(plan.moves):
    fail("correctness", "the ledger kept %d entries, expected %d" % (len(entries), len(plan.moves)))
per_book = {}
for move in plan.moves:
    book = journal_book(facility.tank(move.destination).hall)
    per_book[book] = per_book.get(book, 0) + 1
for book, count in per_book.items():
    if len(ledger.entries_for_book(book)) != count:
        fail("correctness", "book %s holds the wrong number of entries" % book)
if sum(e.count for e in entries) != plan.volume():
    fail("correctness", "the posted entries do not add up to the plan's volume")
if any(e.operator != "rhona" for e in entries):
    fail("correctness", "entries were not booked against the operator")

# ---- refusals leave nothing behind ----------------------------------------
bad_plans = [
    rd.RedistributionPlan([rd.Move("north-24", "N-01", "Z-99", 10)]),
    rd.RedistributionPlan([rd.Move("north-24", "N-01", "S-01", 0)]),
    rd.RedistributionPlan([rd.Move("north-24", "N-01", "S-01", 10 ** 7)]),
]
for bad in bad_plans:
    site = build_site()
    book = StockLedger()
    try:
        apply_redistribution(book, site, bad, "rhona")
    except ValueError:
        pass
    except Exception as exc:
        fail("correctness", "invalid plan raised %s, expected ValueError" % type(exc).__name__)
    else:
        fail("correctness", "invalid plan was accepted: %r" % (bad.moves,))
    if book.entries():
        fail("correctness", "an invalid plan still posted entries")
    if site.tank("N-01").population != 2000:
        fail("correctness", "an invalid plan still moved stock")

empty = apply_redistribution(StockLedger(), build_site(), rd.RedistributionPlan([]), "rhona")
if list(empty.receipts):
    fail("correctness", "an empty plan produced receipts")

# ---- efficiency ------------------------------------------------------------
print("moves in the workload: %d" % len(plan.moves))
print("registry rounds observed: %d" % observed)
print("threshold: %d" % LIMIT)
if observed <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
