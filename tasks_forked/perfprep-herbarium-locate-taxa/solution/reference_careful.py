
"""Careful reference: the flora indexed its taxa when it was compiled."""

import pathlib

SRC = pathlib.Path("herbarium/locate.py")

ADDITION = '''

def locate_taxa(flora, names):
    """Which sheet each named taxon is mounted on."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = flora.named(name).sheet
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
