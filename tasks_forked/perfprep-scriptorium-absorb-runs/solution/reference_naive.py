
"""Naive reference: over the cast() this module already provides."""

import pathlib

SRC = pathlib.Path("scriptorium/proof.py")

ADDITION = '''

def proof_runs(runs):
    """Each run, coded against the font as it stands when that run is reached."""
    out = []
    for i, run in enumerate(runs):
        font = cast(runs[:i + 1])
        out.append(coded(font, run))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
