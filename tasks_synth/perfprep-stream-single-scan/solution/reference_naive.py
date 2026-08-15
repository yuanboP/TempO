
"""Naive reference: compose the statistics that already exist."""

import pathlib

SRC = pathlib.Path("csvscan/stats.py")

ADDITION = '''

BY_NAME = {
    "rows": lambda source, column: row_count(source),
    "sum": column_sum,
    "max": column_max,
    "min": column_min,
    "distinct": distinct_count,
}


def profile(source, column, wanted):
    """The requested statistics about one column."""
    out = {}
    for name in wanted:
        if name not in BY_NAME:
            raise ValueError(name)
        out[name] = BY_NAME[name](source, column)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
