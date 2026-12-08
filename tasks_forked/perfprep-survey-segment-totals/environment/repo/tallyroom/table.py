"""The in-memory shape a survey wave is loaded into."""


class ResponseTable:
    """Columns of raw answers, coded against one codebook."""

    def __init__(self, codebook, columns=None):
        self.codebook = codebook
        self._columns = {}
        self._length = 0
        self._encodings = {}
        for name, values in (columns or {}).items():
            self.add_column(name, values)

    def __len__(self):
        return self._length

    @property
    def column_names(self):
        return list(self._columns)

    def add_column(self, name, values):
        values = list(values)
        if self._columns and len(values) != self._length:
            raise ValueError(
                "column %r has %d rows, table has %d" % (name, len(values), self._length)
            )
        self._columns[name] = values
        self._length = len(values)
        self._encodings.pop(name, None)

    def append_row(self, record):
        for name, values in self._columns.items():
            values.append(record.get(name, ""))
        self._length += 1
        self._encodings.clear()

    def column(self, name):
        try:
            return self._columns[name]
        except KeyError:
            raise KeyError("no column named %r" % (name,))

    def factorize(self, name):
        """Integer codes for a column plus the label each code stands for."""
        encoding = self._encodings.get(name)
        if encoding is None:
            encoding = self.codebook.encode(self.column(name))
            self._encodings[name] = encoding
        return encoding

    def select(self, names):
        return ResponseTable(self.codebook, {name: self.column(name) for name in names})
