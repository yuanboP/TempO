
"""Naive reference: the plural of the lookup() this module already provides."""

import pathlib

SRC = pathlib.Path("bibfmt/inline.py")

ADDITION = '''

def render_many(authority, keys):
    """One inline citation per key, in order."""
    out = []
    for key in keys:
        try:
            record = lookup(authority, key)
        except UnknownKey:
            out.append(f"({key}?)")
            continue
        out.append(render(key, record))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
