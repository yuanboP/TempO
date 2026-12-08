
"""Ledgers."""


class UnknownFolio(KeyError):
    """Raised for a folio the ledger does not carry."""


class Ledger:
    """Rows, addressed by folio.

    Opening a ledger settles where each folio sits; that is what `at` reads.
    """

    def __init__(self, folios, rows):
        if len(folios) != len(rows):
            raise ValueError(f"{len(folios)} folios for {len(rows)} rows")
        self.folios = list(folios)
        self.rows = list(rows)
        self._at = {}
        for i, folio in enumerate(self.folios):
            self._at.setdefault(folio, i)

    def order(self):
        """The folios, in the order they were entered."""
        for folio in self.folios:
            yield folio

    def at(self, folio):
        """Where a folio sits."""
        try:
            return self._at[folio]
        except KeyError:
            raise UnknownFolio(folio) from None

    def carries(self, folio):
        return folio in self._at

    def row(self, folio):
        return self.rows[self.at(folio)]

    def __len__(self):
        return len(self.folios)
