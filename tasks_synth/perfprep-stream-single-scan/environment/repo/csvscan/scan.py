
"""Probes."""


class Probe:
    """Sees every row during one scan."""

    def start(self, source):
        pass

    def row(self, row):
        pass

    def result(self):
        return None


class Count(Probe):
    """How many rows there are."""

    def start(self, source):
        self.n = 0

    def row(self, row):
        self.n += 1

    def result(self):
        return self.n


class Sum(Probe):
    """The total of one column."""

    def __init__(self, column):
        self.column = column

    def start(self, source):
        self.at = source.index_of(self.column)
        self.total = 0

    def row(self, row):
        self.total += float(row[self.at])

    def result(self):
        return self.total


def scan(source, probes):
    """Read the source once and return every probe's result."""
    for probe in probes:
        probe.start(source)
    for row in source.read():
        for probe in probes:
            probe.row(row)
    return [probe.result() for probe in probes]
