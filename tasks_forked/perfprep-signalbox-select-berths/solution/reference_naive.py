
"""Naive reference: the plural of the description_of() this module already provides."""

import pathlib

SRC = pathlib.Path("signalbox/selection.py")

ADDITION = '''

def select_berths(box, codes):
    """What the panel calls each of these berths."""
    out = {}
    for code in codes:
        if code in out:
            continue
        out[code] = description_of(box, code)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
