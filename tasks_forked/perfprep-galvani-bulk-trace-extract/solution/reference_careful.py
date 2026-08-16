
"""Careful reference: the frame answers a keyed read directly."""

import pathlib

SRC = pathlib.Path("galvani/extract.py")

ADDITION = '''

def first_of_each(frame, names):
    """The first value on each named channel."""
    out = {}
    for name in names:
        if name in out or not frame.has(name):
            continue
        out[name] = frame.channel(name)[0]
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
