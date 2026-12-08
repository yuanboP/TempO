
"""Naive reference: the plural of the offset_of() this module already provides."""

import pathlib

SRC = pathlib.Path("probekit/script.py")

ADDITION = '''

def offsets_of(registers, names):
    """Where each named register sits."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = offset_of(registers, name)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
