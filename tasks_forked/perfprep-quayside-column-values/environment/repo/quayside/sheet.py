
"""Manifest sheets."""


class UnknownColumn(KeyError):
    """Raised for a heading the sheet does not declare."""


class Column:
    """One declared column."""

    def __init__(self, heading, kind, width=12, required=False):
        self.heading = heading
        self.kind = kind
        self.width = width
        self.required = required

    def cast(self, raw):
        if raw is None:
            return None
        if self.kind == "number":
            return float(raw)
        if self.kind == "flag":
            return str(raw).lower() in ("1", "true", "yes")
        return str(raw)

    def __repr__(self):
        return f"Column({self.heading!r}, {self.kind!r})"


class Sheet:
    """Columns in declared order, keyed by heading when the sheet is loaded."""

    def __init__(self, columns):
        self.declared = list(columns)
        self._by_heading = {}
        for column in self.declared:
            self._by_heading.setdefault(column.heading, column)

    def order(self):
        """The columns, in the order they were declared."""
        for column in self.declared:
            yield column

    def column(self, heading):
        """The column declared under a heading."""
        try:
            return self._by_heading[heading]
        except KeyError:
            raise UnknownColumn(heading) from None

    def declares(self, heading):
        return heading in self._by_heading

    def headings(self):
        return [c.heading for c in self.declared]

    def __len__(self):
        return len(self.declared)
