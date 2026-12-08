
"""Careful reference: one exchange carries the batch, the way the readings path does."""

import pathlib

SRC = pathlib.Path("anemos/dashboard.py")

ADDITION = '''

def panel(link, names):
    """A tile for each named gauge."""
    from .readings import readings

    got = readings(link, names)
    out = {}
    for name in names:
        if name in got and name not in out:
            out[name] = summarise(got[name])
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
