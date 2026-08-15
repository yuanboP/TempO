"""In-memory table storage."""

from quarry.profile import build_profiles


class Table:
    """A named table with fixed columns."""

    def __init__(self, name, columns, rows):
        self.name = name
        self.columns = list(columns)
        self._data = []
        for row in rows:
            if len(row) != len(self.columns):
                raise ValueError("row width %d does not match %r" % (len(row), self.columns))
            self._data.append(tuple(row))
        self.profile = build_profiles(self.columns, self._data)


class TableStore:
    """Holds loaded tables by name."""

    def __init__(self):
        self._tables = {}

    def load(self, name, columns, rows):
        """Load a table, replacing any previous table with the same name."""
        table = Table(name, columns, rows)
        self._tables[name] = table
        return table

    def table(self, name):
        """Return the table called name."""
        if name not in self._tables:
            raise KeyError(name)
        return self._tables[name]

    def tables(self):
        """Return loaded table names in load order."""
        return list(self._tables)

    def rows(self, name):
        """Return a table's rows in load order."""
        return list(self.table(name)._data)

    def column(self, name, column):
        """Return one column's values in row order."""
        table = self.table(name)
        try:
            index = table.columns.index(column)
        except ValueError:
            raise KeyError(column)
        return [row[index] for row in table._data]
