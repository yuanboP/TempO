
"""Naive reference: over the scan() this module already provides."""

import pathlib

SRC = pathlib.Path("cadastre/survey.py")

ADDITION = '''

def owners_at(atlas, points):
    """Who owns the ground under each point."""
    out = []
    for point in points:
        best = None
        for region in scan(atlas):
            if region.contains(point) and (best is None or region.width() < best.width()):
                best = region
        out.append(best.owner if best else None)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
