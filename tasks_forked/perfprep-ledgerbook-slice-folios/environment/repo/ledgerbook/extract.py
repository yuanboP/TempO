
"""Pulling rows out of a ledger."""

from .ledger import UnknownFolio


def rows_for(ledger, folios):
    """The rows behind a set of folios, in the order asked for."""
    out = []
    for folio in folios:
        if ledger.carries(folio):
            out.append(ledger.row(folio))
    return out


def totals(ledger, folios):
    """What a set of folios adds up to."""
    return sum(row.get("amount", 0) for row in rows_for(ledger, folios))


def missing(ledger, folios):
    """Which of these folios the ledger does not carry, in the order given."""
    return [f for f in folios if not ledger.carries(f)]
