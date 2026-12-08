"""Wagon walks the yard crew already run."""

from cooperage.assay import same_croze
from cooperage.book import CrozeBook


def distinct_on_wagon(lots):
    """First lot of each croze cut, in wagon order."""
    book = CrozeBook()
    chosen = []
    for lot in lots:
        if not book.knows(lot):
            book.mark(lot)
            chosen.append(lot)
    return chosen


def leftover_after(yard, pulled):
    """Yard lots whose croze cut was not among the pulled lots."""
    book = CrozeBook()
    for lot in pulled:
        book.mark(lot)
    kept = []
    for lot in yard:
        if not book.knows(lot):
            kept.append(lot)
    return kept


def missing_from(wanted, yard):
    """Wanted lots whose croze cut does not appear anywhere in the yard."""
    book = CrozeBook()
    for lot in yard:
        book.mark(lot)
    absent = []
    for lot in wanted:
        if not book.knows(lot):
            absent.append(lot)
    return absent


def find_mate(lot, wagon):
    """First lot on the wagon that takes the same croze cut, or None."""
    for other in wagon:
        if same_croze(lot, other):
            return other
    return None


def accept_swap(have, offer):
    """A floor swap is accepted when the offer takes the same croze cut."""
    return same_croze(have, offer)
