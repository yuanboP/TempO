
"""Naive reference: the plural of the shelve() this module already provides."""

import pathlib

SRC = pathlib.Path("folio/trips.py")

ADDITION = '''

def load_trip(cart, items):
    """Put a whole trip onto a cart."""
    items = list(items)
    if cart.depth() + len(items) > cart.capacity:
        from .cart import CartFull
        raise CartFull(f"cart holds {cart.capacity}")
    slots = []
    for item in items:
        slots.append(cart.depth())
        shelve(cart, item)
    return slots
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
