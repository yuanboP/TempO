
"""Naive reference: the plural of the sheet_of() this module already provides."""

import pathlib

SRC = pathlib.Path("herbarium/locate.py")

ADDITION = '''

def locate_taxa(flora, names):
    """Which sheet each named taxon is mounted on."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = sheet_of(flora, name)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
