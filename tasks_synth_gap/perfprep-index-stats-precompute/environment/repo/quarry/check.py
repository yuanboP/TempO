"""Data checks."""

from quarry import scan


def verify_unique(store, table, column):
    """True when every value in the column appears exactly once."""
    return scan.distinct_count(store, table, column) == len(store.rows(table))


def verify_within(store, table, column, low, high):
    """True when every value in the column falls inside [low, high]."""
    bounds = scan.value_range(store, table, column)
    if bounds is None:
        return True
    return bounds[0] >= low and bounds[1] <= high
