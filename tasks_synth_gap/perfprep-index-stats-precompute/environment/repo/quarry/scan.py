"""Column scans."""


def distinct_count(store, table, column):
    """Count the distinct values in a column."""
    seen = set()
    for value in store.column(table, column):
        seen.add(value)
    return len(seen)


def value_range(store, table, column):
    """Return (min, max) over a column, or None when the table is empty."""
    values = store.column(table, column)
    if not values:
        return None
    return (min(values), max(values))


def frequency(store, table, column, value):
    """Count the rows where the column equals value."""
    return sum(1 for held in store.column(table, column) if held == value)
