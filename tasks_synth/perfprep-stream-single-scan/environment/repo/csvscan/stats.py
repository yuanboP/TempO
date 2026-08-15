
"""Single statistics over a source."""


def row_count(source):
    """How many rows the source has."""
    return sum(1 for _ in source.read())


def column_sum(source, column):
    """The total of one column."""
    at = source.index_of(column)
    return sum(float(row[at]) for row in source.read())


def column_max(source, column):
    """The largest value in one column."""
    at = source.index_of(column)
    best = None
    for row in source.read():
        value = float(row[at])
        if best is None or value > best:
            best = value
    return best


def column_min(source, column):
    """The smallest value in one column."""
    at = source.index_of(column)
    best = None
    for row in source.read():
        value = float(row[at])
        if best is None or value < best:
            best = value
    return best


def distinct_count(source, column):
    """How many different values one column holds."""
    at = source.index_of(column)
    return len({row[at] for row in source.read()})
