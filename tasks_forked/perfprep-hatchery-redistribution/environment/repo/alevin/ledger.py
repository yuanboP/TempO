"""The stock ledger: movements written down and posted to the registry."""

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
