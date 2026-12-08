
"""Careful reference: refresh once, the way the quoting path does."""

import pathlib

SRC = pathlib.Path("tarifflow/desk.py")

ADDITION = '''

def quote_run(table, orders):
    """What each order of a run costs."""
    from .quoting import quote
    from .source import UnknownBand

    table.refresh()
    out = []
    for order in orders:
        try:
            out.append(quote(table, order))
        except UnknownBand:
            out.append(None)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
