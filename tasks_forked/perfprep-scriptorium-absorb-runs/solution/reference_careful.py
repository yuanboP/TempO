
"""Careful reference: the font is extended run by run, the way paging does it."""

import pathlib

SRC = pathlib.Path("scriptorium/proof.py")

ADDITION = '''

def proof_runs(runs):
    """Each run, coded against the font as it stands when that run is reached."""
    from .font import Font

    font = Font("proof")
    out = []
    for run in runs:
        font.absorb(run)
        out.append(coded(font, run))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
