"""Redistribution: levelling the fill of tanks across a hatchery."""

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
