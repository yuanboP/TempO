
"""Careful reference: one read, every statistic."""

import pathlib

SRC = pathlib.Path("csvscan/stats.py")

ADDITION = '''

KNOWN = ("rows", "sum", "max", "min", "distinct")


def profile(source, column, wanted):
    """The requested statistics about one column."""
    wanted = list(wanted)
    for name in wanted:
        if name not in KNOWN:
            raise ValueError(name)
    if not wanted:
        return {}
    at = source.index_of(column)
    rows = 0
    total = 0.0
    biggest = None
    smallest = None
    seen = set()
    for row in source.read():
        rows += 1
        raw = row[at]
        value = float(raw)
        total += value
        if biggest is None or value > biggest:
            biggest = value
        if smallest is None or value < smallest:
            smallest = value
        seen.add(raw)
    everything = {
        "rows": rows,
        "sum": total if rows else 0,
        "max": biggest,
        "min": smallest,
        "distinct": len(seen),
    }
    return {name: everything[name] for name in wanted}
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
