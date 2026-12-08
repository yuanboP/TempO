
"""Slicing a ledger."""

from .ledger import UnknownFolio


def row_of(ledger, folio):
    """Where a folio sits, found by walking the entry order."""
    for i, entered in enumerate(ledger.order()):
        if entered == folio:
            return i
    raise UnknownFolio(folio)


def after(ledger, folio):
    """The folios entered after this one, in entry order."""
    out, seen = [], False
    for entered in ledger.order():
        if seen:
            out.append(entered)
        if entered == folio and not seen:
            seen = True
    if not seen:
        raise UnknownFolio(folio)
    return out


def span(ledger, first, last):
    """The folios from one to another inclusive, in entry order."""
    lo, hi = row_of(ledger, first), row_of(ledger, last)
    if lo > hi:
        lo, hi = hi, lo
    return ledger.folios[lo:hi + 1]
