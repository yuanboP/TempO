"""Harvest draws: pulling stock out of rearing tanks into the loading bay."""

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
