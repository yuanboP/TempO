
"""Careful reference: one session for the run, the way the reference list does it."""

import pathlib

SRC = pathlib.Path("bibfmt/inline.py")

ADDITION = '''

def render_many(authority, keys):
    """One inline citation per key, in order."""
    from .session import Session

    session = Session(authority)
    out = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            out.append(f"({key}?)")
            continue
        out.append(render(key, record))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
