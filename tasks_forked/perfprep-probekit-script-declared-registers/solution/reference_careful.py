
"""Careful reference: the set's own name map answers this directly."""

import pathlib

SRC = pathlib.Path("probekit/script.py")

ADDITION = '''

def offsets_of(registers, names):
    """Where each named register sits."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = registers.named(name).offset
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
