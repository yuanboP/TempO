
"""Naive reference: the plural of the scan_for() this module already provides."""

import pathlib

SRC = pathlib.Path("galvani/extract.py")

ADDITION = '''

def first_of_each(frame, names):
    """The first value on each named channel."""
    out = {}
    for name in names:
        if name in out:
            continue
        try:
            out[name] = scan_for(frame, name)
        except MissingChannel:
            continue
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
