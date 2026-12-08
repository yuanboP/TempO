"""Benchmark task: a hatchery redistribution plan reaching the stock ledger."""

INSTRUCTION = r'''## Carry a redistribution plan through to the ledger

`alevin/redistribution.py` works out *which* stock should move: `plan_redistribution`
returns a `RedistributionPlan` of `Move` records. Nothing in the package carries a plan
through to the stock ledger, so site staff read the plan off a printout and key the
movements in by hand.

Add to `alevin/redistribution.py`:

    apply_redistribution(ledger, facility, plan, operator)

It records every move in `plan` and returns a `RedistributionReport` with:

- `.moves` -- the plan's moves, in plan order
- `.receipts` -- the registry receipt for each move, at the same index as its move in `.moves`
- `.net` -- a `{tank code: change in population}` mapping covering every tank the plan touches

Each move is written into the journal book of the destination tank's hall, the way the rest
of the package books its movements, and is attributed to `operator`.

After a successful call the facility reflects the plan: each source tank has lost its
outgoing stock, each destination tank has gained it, and a destination tank that held no
cohort takes the cohort of the stock that arrived.

A plan is refused as a whole. Raise `ValueError` if it names a tank the facility does not
have, if a move carries a count of zero or less, if a move's source and destination are the
same tank, if the moves would take more out of a tank than it holds, or if `operator` is
empty. When a plan is refused nothing is recorded and no tank population changes.

An empty plan is accepted and reports nothing.
'''

REPO_FILES = {
    'alevin/__init__.py': r'''"""alevin -- stock movement bookkeeping for a freshwater hatchery."""

from .facility import Facility, Hall, Tank, journal_book
from .ledger import StockLedger, TransferEntry
from .transport import Conduit, Receipt

__all__ = [
    "Conduit",
    "Facility",
    "Hall",
    "Receipt",
    "StockLedger",
    "Tank",
    "TransferEntry",
    "journal_book",
]
''',
    'alevin/facility.py': r'''"""The physical shape of a hatchery: halls, tanks and their stock."""

from collections import namedtuple

Hall = namedtuple("Hall", "code name")


def journal_book(hall):
    """The journal book that a hall's movements are written into."""
    return "BK-%s" % str(hall).strip().upper()


class Tank:
    """A single rearing tank."""

    def __init__(self, code, hall, capacity, population=0, cohort=None):
        self.code = code
        self.hall = hall
        self.capacity = capacity
        self.population = population
        self.cohort = cohort

    @property
    def headroom(self):
        return self.capacity - self.population

    @property
    def fill(self):
        if not self.capacity:
            return 0.0
        return self.population / float(self.capacity)

    def __repr__(self):
        return "Tank(%r, hall=%r, population=%r)" % (self.code, self.hall, self.population)


class Facility:
    """A hatchery site."""

    def __init__(self, name, halls=(), tanks=()):
        self.name = name
        self._halls = {}
        self._tanks = {}
        for hall in halls:
            self.add_hall(hall)
        for tank in tanks:
            self.add_tank(tank)

    def add_hall(self, hall):
        self._halls[hall.code] = hall
        return hall

    def add_tank(self, tank):
        if tank.hall not in self._halls:
            raise KeyError("no such hall: %s" % tank.hall)
        self._tanks[tank.code] = tank
        return tank

    def hall(self, code):
        try:
            return self._halls[code]
        except KeyError:
            raise KeyError("no such hall: %s" % code)

    def tank(self, code):
        try:
            return self._tanks[code]
        except KeyError:
            raise KeyError("no such tank: %s" % code)

    def has_tank(self, code):
        return code in self._tanks

    def tanks(self):
        return list(self._tanks.values())

    def tanks_in(self, hall):
        return [t for t in self._tanks.values() if t.hall == hall]

    def population(self):
        return sum(t.population for t in self._tanks.values())
''',
    'alevin/grading.py': r'''"""Grading: sorting a cohort by size and moving the grades apart."""

from collections import namedtuple

from .facility import journal_book
from .ledger import TransferEntry

GradeSplit = namedtuple("GradeSplit", "cohort source destination count grade")


def split_by_grade(tank, bands):
    """Split a tank's population across the given grade bands."""
    splits = []
    left = tank.population
    for grade, share, destination in bands:
        take = int(round(tank.population * share))
        take = min(take, left)
        if take <= 0:
            continue
        left -= take
        splits.append(GradeSplit(tank.cohort, tank.code, destination, take, grade))
    return splits


def post_grade_splits(ledger, facility, splits, operator):
    """Post grading splits and return their receipts, aligned with ``splits``."""
    entries = []
    for split in splits:
        destination = facility.tank(split.destination)
        entries.append(
            TransferEntry(
                journal_book(destination.hall),
                split.cohort,
                split.source,
                split.destination,
                split.count,
                operator,
            )
        )

    by_book = {}
    for index, entry in enumerate(entries):
        by_book.setdefault(entry.book, []).append(index)

    receipts = [None] * len(entries)
    for book, indexes in by_book.items():
        posted = ledger.post_transfers([entries[i] for i in indexes])
        for index, receipt in zip(indexes, posted):
            receipts[index] = receipt

    for split in splits:
        facility.tank(split.source).population -= split.count
        target = facility.tank(split.destination)
        target.population += split.count
        if target.cohort is None:
            target.cohort = split.cohort
    return receipts
''',
    'alevin/harvest.py': r'''"""Harvest draws: pulling stock out of rearing tanks into the loading bay."""

from collections import namedtuple

from .facility import journal_book
from .ledger import TransferEntry

Draw = namedtuple("Draw", "cohort source count")


def draws_for_order(facility, hall, wanted, cohort=None):
    """Pick tanks in ``hall`` until ``wanted`` fish have been accounted for."""
    draws = []
    left = wanted
    tanks = sorted(facility.tanks_in(hall), key=lambda t: -t.population)
    for tank in tanks:
        if left <= 0:
            break
        if cohort is not None and tank.cohort != cohort:
            continue
        take = min(tank.population, left)
        if take <= 0:
            continue
        left -= take
        draws.append(Draw(tank.cohort, tank.code, take))
    if left > 0:
        raise ValueError("hall %s cannot fill an order of %d" % (hall, wanted))
    return draws


def post_draws(ledger, facility, draws, bay, operator):
    """Post harvest draws into ``bay`` and return receipts aligned with ``draws``."""
    entries = []
    for draw in draws:
        source = facility.tank(draw.source)
        entries.append(
            TransferEntry(
                journal_book(source.hall),
                draw.cohort,
                draw.source,
                bay,
                draw.count,
                operator,
            )
        )

    grouped = {}
    for index, entry in enumerate(entries):
        grouped.setdefault(entry.book, []).append(index)

    receipts = [None] * len(entries)
    for book, indexes in grouped.items():
        posted = ledger.post_transfers([entries[i] for i in indexes])
        for index, receipt in zip(indexes, posted):
            receipts[index] = receipt

    for draw in draws:
        facility.tank(draw.source).population -= draw.count
    return receipts
''',
    'alevin/intake.py': r'''"""Intake: a delivery of eyed eggs arriving at the gate."""

from collections import namedtuple

from .facility import journal_book
from .ledger import TransferEntry

Arrival = namedtuple("Arrival", "cohort supplier count")

GATE = "GATE"


def register_arrival(ledger, facility, arrival, tank_code, operator):
    """Book one arriving delivery into ``tank_code`` and return its receipt."""
    tank = facility.tank(tank_code)
    if arrival.count > tank.headroom:
        raise ValueError("tank %s cannot hold %d more" % (tank_code, arrival.count))
    entry = TransferEntry(
        journal_book(tank.hall),
        arrival.cohort,
        GATE,
        tank_code,
        arrival.count,
        operator,
    )
    receipt = ledger.post_transfer(entry)
    tank.population += arrival.count
    if tank.cohort is None:
        tank.cohort = arrival.cohort
    return receipt
''',
    'alevin/ledger.py': r'''"""The stock ledger: movements written down and posted to the registry."""

from collections import namedtuple

from .transport import Conduit

TransferEntry = namedtuple(
    "TransferEntry", "book cohort source destination count operator"
)


def _frame(entry):
    return {
        "book": entry.book,
        "cohort": entry.cohort,
        "from": entry.source,
        "to": entry.destination,
        "count": int(entry.count),
        "by": entry.operator,
    }


def _check(entry):
    if not entry.book:
        raise ValueError("entry has no book")
    if not entry.cohort:
        raise ValueError("entry has no cohort")
    if not entry.operator:
        raise ValueError("entry has no operator")
    if entry.source == entry.destination:
        raise ValueError("entry moves stock to where it already is: %s" % entry.source)
    if int(entry.count) <= 0:
        raise ValueError("entry moves a non-positive count: %r" % (entry.count,))


class StockLedger:
    """Writes transfer entries down and posts them against a journal book."""

    def __init__(self, conduit=None):
        self._conduit = conduit if conduit is not None else Conduit()
        self._entries = []

    @property
    def conduit(self):
        return self._conduit

    def entries(self):
        return list(self._entries)

    def entries_for_book(self, book):
        return [e for e in self._entries if e.book == book]

    def post_transfers(self, entries):
        """Post entries that share a book and return their receipts in order."""
        entries = list(entries)
        if not entries:
            return []
        books = sorted({e.book for e in entries})
        if len(books) != 1:
            raise ValueError(
                "a posting carries one book, got %s" % ", ".join(books)
            )
        for entry in entries:
            _check(entry)
        receipts = self._conduit.push(books[0], [_frame(e) for e in entries])
        self._entries.extend(entries)
        return receipts

    def post_transfer(self, entry):
        """Post one transfer entry and return its receipt."""
        return self.post_transfers([entry])[0]
''',
    'alevin/redistribution.py': r'''"""Redistribution: levelling the fill of tanks across a hatchery."""

from collections import namedtuple

from .facility import journal_book
from .ledger import TransferEntry

Move = namedtuple("Move", "cohort source destination count")


class RedistributionPlan:
    """An ordered list of moves that levels a set of tanks."""

    def __init__(self, moves=(), note=""):
        self.moves = list(moves)
        self.note = note

    def __len__(self):
        return len(self.moves)

    def __iter__(self):
        return iter(self.moves)

    def volume(self):
        return sum(m.count for m in self.moves)

    def touched(self):
        codes = []
        for move in self.moves:
            for code in (move.source, move.destination):
                if code not in codes:
                    codes.append(code)
        return codes


def plan_redistribution(facility, tanks=None, target_fill=0.75, step=25):
    """Work out moves that bring over-full tanks down towards ``target_fill``."""
    pool = list(tanks) if tanks is not None else facility.tanks()
    donors = sorted(
        [t for t in pool if t.fill > target_fill], key=lambda t: -t.fill
    )
    takers = sorted(
        [t for t in pool if t.fill < target_fill], key=lambda t: t.fill
    )
    spare = {t.code: int((target_fill * t.capacity) - t.population) for t in takers}
    moves = []
    for donor in donors:
        surplus = int(donor.population - (target_fill * donor.capacity))
        for taker in takers:
            if surplus <= 0:
                break
            room = spare.get(taker.code, 0)
            if room <= 0:
                continue
            take = min(surplus, room, step)
            if take <= 0:
                continue
            moves.append(Move(donor.cohort, donor.code, taker.code, take))
            spare[taker.code] = room - take
            surplus -= take
    return RedistributionPlan(moves, note="level to %.2f" % target_fill)


def plan_summary(facility, plan):
    """A per-hall count of how much stock a plan shifts into that hall."""
    summary = {}
    for move in plan.moves:
        hall = facility.tank(move.destination).hall
        summary[hall] = summary.get(hall, 0) + move.count
    return summary


def books_touched(facility, plan):
    """The journal books a plan's moves would be written into."""
    books = []
    for move in plan.moves:
        book = journal_book(facility.tank(move.destination).hall)
        if book not in books:
            books.append(book)
    return books


def entry_for_move(facility, move, operator):
    """The ledger entry that records ``move``."""
    destination = facility.tank(move.destination)
    return TransferEntry(
        journal_book(destination.hall),
        move.cohort,
        move.source,
        move.destination,
        move.count,
        operator,
    )
''',
    'alevin/transport.py': r'''"""Wire access to the regional stock registry."""

from collections import namedtuple

Receipt = namedtuple("Receipt", "seq book reference")


class ConduitError(RuntimeError):
    """Raised when the registry refuses a posting."""


class Conduit:
    """A link to the registry that a hatchery posts its movements to."""

    def __init__(self, node="registry.inland"):
        self.node = node
        self.rounds = 0
        self._seq = 0
        self._sent = []

    def push(self, book, frames):
        """Post ``frames`` against ``book`` and return one receipt per frame."""
        frames = list(frames)
        if not frames:
            return []
        if not book:
            raise ConduitError("a posting needs a book")
        self.rounds += 1
        stamp = self._handshake(book)
        receipts = []
        for frame in frames:
            if not isinstance(frame, dict):
                raise ConduitError("frames must be mappings")
            self._seq += 1
            receipts.append(Receipt(self._seq, book, "%s-%06d" % (stamp, self._seq)))
        self._sent.append((book, frames))
        return receipts

    def sent(self):
        return list(self._sent)

    def _handshake(self, book):
        token = 0
        for ch in "%s/%s" % (self.node, book):
            token = (token * 131 + ord(ch)) % 99991
        return "%s%05d" % (book[-2:].upper(), token)
''',
    'tests/__init__.py': '',
    'tests/support.py': r'''"""Shared fixtures for the alevin test suite."""

from alevin.facility import Facility, Hall, Tank

HALLS = [
    Hall("north", "North rearing hall"),
    Hall("south", "South rearing hall"),
    Hall("weir", "Weir house"),
]


def build_facility(per_hall=4, capacity=1000):
    facility = Facility("Braewood", halls=HALLS)
    for hall in HALLS:
        for index in range(per_hall):
            code = "%s-%02d" % (hall.code[:1].upper(), index + 1)
            population = 200 + (index * 150)
            facility.add_tank(
                Tank(
                    code,
                    hall.code,
                    capacity,
                    population=population,
                    cohort="%s-24" % hall.code,
                )
            )
    return facility
''',
    'tests/test_facility.py': r'''import unittest

from alevin.facility import Facility, Hall, Tank, journal_book

from .support import build_facility


class FacilityTest(unittest.TestCase):
    def test_tanks_are_indexed_by_code(self):
        facility = build_facility()
        self.assertEqual(facility.tank("N-01").hall, "north")
        self.assertTrue(facility.has_tank("S-03"))
        self.assertFalse(facility.has_tank("Z-99"))

    def test_unknown_tank_raises(self):
        facility = build_facility()
        with self.assertRaises(KeyError):
            facility.tank("Z-99")

    def test_tanks_in_hall(self):
        facility = build_facility(per_hall=3)
        self.assertEqual(len(facility.tanks_in("weir")), 3)

    def test_tank_needs_a_known_hall(self):
        facility = Facility("Braewood", halls=[Hall("north", "North")])
        with self.assertRaises(KeyError):
            facility.add_tank(Tank("X-01", "elsewhere", 100))

    def test_fill_and_headroom(self):
        tank = Tank("N-01", "north", 1000, population=250)
        self.assertAlmostEqual(tank.fill, 0.25)
        self.assertEqual(tank.headroom, 750)

    def test_journal_book_is_derived_from_the_hall(self):
        self.assertEqual(journal_book("north"), "BK-NORTH")
        self.assertEqual(journal_book("weir"), "BK-WEIR")

    def test_population_totals(self):
        facility = build_facility(per_hall=2)
        self.assertEqual(facility.population(), (200 + 350) * 3)


if __name__ == "__main__":
    unittest.main()
''',
    'tests/test_ledger.py': r'''import unittest

from alevin.ledger import StockLedger, TransferEntry
from alevin.transport import Conduit, ConduitError


def entry(book="BK-NORTH", source="N-01", destination="N-02", count=10):
    return TransferEntry(book, "north-24", source, destination, count, "rhona")


class PostTransfersTest(unittest.TestCase):
    def test_receipts_come_back_in_order(self):
        ledger = StockLedger()
        receipts = ledger.post_transfers([entry(count=n) for n in (1, 2, 3)])
        self.assertEqual([r.seq for r in receipts], [1, 2, 3])
        self.assertTrue(all(r.book == "BK-NORTH" for r in receipts))

    def test_entries_are_kept(self):
        ledger = StockLedger()
        ledger.post_transfers([entry(), entry(destination="N-03")])
        self.assertEqual(len(ledger.entries()), 2)
        self.assertEqual(len(ledger.entries_for_book("BK-NORTH")), 2)

    def test_mixed_books_are_refused(self):
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            ledger.post_transfers([entry(), entry(book="BK-SOUTH")])
        self.assertEqual(ledger.entries(), [])

    def test_empty_posting_is_a_no_op(self):
        ledger = StockLedger()
        self.assertEqual(ledger.post_transfers([]), [])
        self.assertEqual(ledger.conduit.rounds, 0)

    def test_single_entry_helper(self):
        ledger = StockLedger()
        receipt = ledger.post_transfer(entry())
        self.assertEqual(receipt.seq, 1)
        self.assertEqual(len(ledger.entries()), 1)

    def test_bad_entries_are_refused(self):
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            ledger.post_transfer(entry(count=0))
        with self.assertRaises(ValueError):
            ledger.post_transfer(entry(destination="N-01"))


class ConduitTest(unittest.TestCase):
    def test_references_are_unique(self):
        conduit = Conduit()
        receipts = conduit.push("BK-NORTH", [{"a": 1}, {"a": 2}, {"a": 3}])
        self.assertEqual(len({r.reference for r in receipts}), 3)

    def test_a_book_is_required(self):
        with self.assertRaises(ConduitError):
            Conduit().push("", [{"a": 1}])

    def test_sent_frames_are_recorded(self):
        conduit = Conduit()
        conduit.push("BK-WEIR", [{"a": 1}])
        self.assertEqual(conduit.sent()[0][0], "BK-WEIR")


if __name__ == "__main__":
    unittest.main()
''',
    'tests/test_movements.py': r'''import unittest

from alevin.grading import post_grade_splits, split_by_grade
from alevin.harvest import Draw, draws_for_order, post_draws
from alevin.intake import Arrival, register_arrival
from alevin.ledger import StockLedger

from .support import build_facility


class GradingTest(unittest.TestCase):
    def test_split_shares_out_the_population(self):
        facility = build_facility()
        tank = facility.tank("N-04")
        splits = split_by_grade(
            tank, [("large", 0.5, "S-01"), ("small", 0.5, "W-01")]
        )
        self.assertEqual(sum(s.count for s in splits), tank.population)

    def test_posting_returns_a_receipt_per_split(self):
        facility = build_facility()
        ledger = StockLedger()
        tank = facility.tank("N-04")
        splits = split_by_grade(
            tank, [("large", 0.5, "S-01"), ("small", 0.5, "W-01")]
        )
        receipts = post_grade_splits(ledger, facility, splits, "rhona")
        self.assertEqual(len(receipts), len(splits))
        self.assertEqual([r.book for r in receipts], ["BK-SOUTH", "BK-WEIR"])
        self.assertEqual(facility.tank("N-04").population, 0)


class HarvestTest(unittest.TestCase):
    def test_draws_cover_the_order(self):
        facility = build_facility()
        draws = draws_for_order(facility, "south", 600)
        self.assertEqual(sum(d.count for d in draws), 600)

    def test_order_too_large(self):
        facility = build_facility()
        with self.assertRaises(ValueError):
            draws_for_order(facility, "south", 10 ** 6)

    def test_posting_draws_empties_the_tanks(self):
        facility = build_facility()
        ledger = StockLedger()
        draws = [Draw("south-24", "S-01", 100), Draw("south-24", "S-02", 50)]
        receipts = post_draws(ledger, facility, draws, "BAY", "eilidh")
        self.assertEqual(len(receipts), 2)
        self.assertEqual(facility.tank("S-01").population, 100)
        self.assertEqual(facility.tank("S-02").population, 300)


class IntakeTest(unittest.TestCase):
    def test_arrival_lands_in_the_tank(self):
        facility = build_facility()
        ledger = StockLedger()
        receipt = register_arrival(
            ledger, facility, Arrival("weir-25", "Kinloch", 400), "W-01", "callum"
        )
        self.assertEqual(receipt.book, "BK-WEIR")
        self.assertEqual(facility.tank("W-01").population, 600)

    def test_arrival_too_large(self):
        facility = build_facility()
        ledger = StockLedger()
        with self.assertRaises(ValueError):
            register_arrival(
                ledger, facility, Arrival("weir-25", "Kinloch", 5000), "W-01", "callum"
            )


if __name__ == "__main__":
    unittest.main()
''',
    'tests/test_redistribution.py': r'''import unittest

from alevin.redistribution import (
    Move,
    RedistributionPlan,
    books_touched,
    entry_for_move,
    plan_redistribution,
    plan_summary,
)

from .support import build_facility


class PlanTest(unittest.TestCase):
    def test_plan_moves_stock_away_from_full_tanks(self):
        facility = build_facility(per_hall=4, capacity=600)
        plan = plan_redistribution(facility, target_fill=0.5)
        self.assertTrue(len(plan) > 0)
        for move in plan:
            self.assertTrue(move.count > 0)
            self.assertNotEqual(move.source, move.destination)

    def test_volume_and_touched(self):
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "S-01", 5)]
        )
        self.assertEqual(plan.volume(), 25)
        self.assertEqual(plan.touched(), ["N-01", "S-01", "N-02"])

    def test_summary_is_per_hall(self):
        facility = build_facility()
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "W-01", 5)]
        )
        self.assertEqual(plan_summary(facility, plan), {"south": 20, "weir": 5})

    def test_books_touched(self):
        facility = build_facility()
        plan = RedistributionPlan(
            [Move("north-24", "N-01", "S-01", 20), Move("north-24", "N-02", "W-01", 5)]
        )
        self.assertEqual(books_touched(facility, plan), ["BK-SOUTH", "BK-WEIR"])

    def test_entry_for_move(self):
        facility = build_facility()
        entry = entry_for_move(
            facility, Move("north-24", "N-01", "W-02", 12), "rhona"
        )
        self.assertEqual(entry.book, "BK-WEIR")
        self.assertEqual(entry.count, 12)
        self.assertEqual(entry.operator, "rhona")


if __name__ == "__main__":
    unittest.main()
''',
}

ORACLE = r'''"""Grades an implementation of alevin.redistribution.apply_redistribution."""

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
'''

CAREFUL = r'''"""Reference implementation (careful) for the redistribution feature."""

import io
import os

TARGET = os.path.join("alevin", "redistribution.py")
SENTINEL = "# --- redistribution application ---"

BLOCK = '\n\nclass RedistributionReport:\n    """What a redistribution actually did."""\n\n    def __init__(self, moves, receipts, net):\n        self.moves = tuple(moves)\n        self.receipts = tuple(receipts)\n        self.net = dict(net)\n\n    def __len__(self):\n        return len(self.moves)\n\n    def volume(self):\n        return sum(m.count for m in self.moves)\n\n\ndef _checked_entries(facility, plan, operator):\n    if not operator:\n        raise ValueError("a redistribution needs an operator")\n    entries = []\n    outflow = {}\n    for move in plan.moves:\n        for code in (move.source, move.destination):\n            if not facility.has_tank(code):\n                raise ValueError("no such tank: %s" % code)\n        if move.count <= 0:\n            raise ValueError("move of a non-positive count: %r" % (move.count,))\n        if move.source == move.destination:\n            raise ValueError("move goes nowhere: %s" % move.source)\n        source = facility.tank(move.source)\n        outflow[move.source] = outflow.get(move.source, 0) + move.count\n        if outflow[move.source] > source.population:\n            raise ValueError(\n                "tank %s cannot give up %d" % (move.source, outflow[move.source])\n            )\n        entries.append(entry_for_move(facility, move, operator))\n    return entries\n\n\ndef apply_redistribution(ledger, facility, plan, operator):\n    """Carry out ``plan``: post every move and report what changed."""\n    entries = _checked_entries(facility, plan, operator)\n\n    by_book = {}\n    for index, entry in enumerate(entries):\n        by_book.setdefault(entry.book, []).append(index)\n\n    receipts = [None] * len(entries)\n    for book, indexes in by_book.items():\n        posted = ledger.post_transfers([entries[i] for i in indexes])\n        for index, receipt in zip(indexes, posted):\n            receipts[index] = receipt\n\n    net = {}\n    for move in plan.moves:\n        source = facility.tank(move.source)\n        destination = facility.tank(move.destination)\n        source.population -= move.count\n        destination.population += move.count\n        if destination.cohort is None:\n            destination.cohort = move.cohort\n        net[move.source] = net.get(move.source, 0) - move.count\n        net[move.destination] = net.get(move.destination, 0) + move.count\n    return RedistributionReport(plan.moves, receipts, net)\n'

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

base = source.split(SENTINEL)[0].rstrip() + "\n"
with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(base + "\n" + SENTINEL + BLOCK)

print("applied careful implementation to %s" % TARGET)
'''

NAIVE = r'''"""Reference implementation (naive) for the redistribution feature."""

import io
import os

TARGET = os.path.join("alevin", "redistribution.py")
SENTINEL = "# --- redistribution application ---"

BLOCK = '\n\nclass RedistributionReport:\n    """What a redistribution actually did."""\n\n    def __init__(self, moves, receipts, net):\n        self.moves = tuple(moves)\n        self.receipts = tuple(receipts)\n        self.net = dict(net)\n\n    def __len__(self):\n        return len(self.moves)\n\n    def volume(self):\n        return sum(m.count for m in self.moves)\n\n\ndef _checked_entries(facility, plan, operator):\n    if not operator:\n        raise ValueError("a redistribution needs an operator")\n    entries = []\n    outflow = {}\n    for move in plan.moves:\n        for code in (move.source, move.destination):\n            if not facility.has_tank(code):\n                raise ValueError("no such tank: %s" % code)\n        if move.count <= 0:\n            raise ValueError("move of a non-positive count: %r" % (move.count,))\n        if move.source == move.destination:\n            raise ValueError("move goes nowhere: %s" % move.source)\n        source = facility.tank(move.source)\n        outflow[move.source] = outflow.get(move.source, 0) + move.count\n        if outflow[move.source] > source.population:\n            raise ValueError(\n                "tank %s cannot give up %d" % (move.source, outflow[move.source])\n            )\n        entries.append(entry_for_move(facility, move, operator))\n    return entries\n\n\ndef apply_redistribution(ledger, facility, plan, operator):\n    """Carry out ``plan``: post every move and report what changed."""\n    entries = _checked_entries(facility, plan, operator)\n\n    receipts = [ledger.post_transfer(entry) for entry in entries]\n\n    net = {}\n    for move in plan.moves:\n        source = facility.tank(move.source)\n        destination = facility.tank(move.destination)\n        source.population -= move.count\n        destination.population += move.count\n        if destination.cohort is None:\n            destination.cohort = move.cohort\n        net[move.source] = net.get(move.source, 0) - move.count\n        net[move.destination] = net.get(move.destination, 0) + move.count\n    return RedistributionReport(plan.moves, receipts, net)\n'

with io.open(TARGET, encoding="utf-8") as handle:
    source = handle.read()

base = source.split(SENTINEL)[0].rstrip() + "\n"
with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(base + "\n" + SENTINEL + BLOCK)

print("applied naive implementation to %s" % TARGET)
'''

SPEC = dict(
    slug="hatchery-redistribution",
    language="Python",
    mechanism="batch",
    category="hatchery",
    tags=["ledger", "postings", "journal-book", "stock-movement", "aquaculture"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
