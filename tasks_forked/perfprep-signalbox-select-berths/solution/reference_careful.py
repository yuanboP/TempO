
"""Careful reference: the box keyed its berths when it was commissioned."""

import pathlib

SRC = pathlib.Path("signalbox/selection.py")

ADDITION = '''

def select_berths(box, codes):
    """What the panel calls each of these berths."""
    out = {}
    for code in codes:
        if code in out:
            continue
        out[code] = box.on(code).description
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
