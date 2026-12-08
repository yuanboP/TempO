
"""Careful reference: one placement for the run, the way intake does it."""

import pathlib

SRC = pathlib.Path("folio/trips.py")

ADDITION = '''

def load_trip(cart, items):
    """Put a whole trip onto a cart."""
    items = list(items)
    if not items:
        return []
    start = cart.depth()
    cart.place(items)
    return list(range(start, start + len(items)))
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
