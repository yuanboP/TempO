"""Grading: sorting a cohort by size and moving the grades apart."""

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
