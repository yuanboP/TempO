
"""Catalogued pieces."""


class Piece:
    """One catalogued piece."""

    def __init__(self, accession, title, maker_id, year=None):
        self.accession = accession
        self.title = title
        self.maker_id = maker_id
        self.year = year

    def __repr__(self):
        return f"Piece({self.accession!r}, {self.title!r})"
