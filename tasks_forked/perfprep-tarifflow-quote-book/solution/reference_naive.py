
"""Naive reference: over the fresh_table() this module already provides."""

import pathlib

SRC = pathlib.Path("tarifflow/desk.py")

ADDITION = '''

def quote_run(table, orders):
    """What each order of a run costs."""
    from .quoting import quote
    from .source import UnknownBand

    out = []
    for order in orders:
        current = fresh_table(table.source)
        try:
            out.append(quote(current, order))
        except UnknownBand:
            out.append(None)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
