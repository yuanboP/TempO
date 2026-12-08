
"""Naive reference: the plural of the tile() this module already provides."""

import pathlib

SRC = pathlib.Path("anemos/dashboard.py")

ADDITION = '''

def panel(link, names):
    """A tile for each named gauge."""
    out = {}
    for name in names:
        if name in out:
            continue
        got = tile(link, name)
        if got is not None:
            out[name] = got
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
