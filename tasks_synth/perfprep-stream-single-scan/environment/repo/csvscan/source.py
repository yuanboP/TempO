
"""The row source."""


class Source:
    """A header and the rows under it."""

    def __init__(self, header, rows):
        self.header = list(header)
        self._rows = [list(row) for row in rows]

    def read(self):
        """Read the source through, yielding one row at a time."""
        for row in self._rows:
            yield list(row)

    def index_of(self, column):
        """Which position a column sits at."""
        return self.header.index(column)

    def __len__(self):
        return len(self._rows)
