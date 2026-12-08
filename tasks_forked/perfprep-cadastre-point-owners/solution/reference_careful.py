
"""Careful reference: the atlas descends, the way the ownership path asks it to."""

import pathlib

SRC = pathlib.Path("cadastre/survey.py")

ADDITION = '''

def owners_at(atlas, points):
    """Who owns the ground under each point."""
    from .regions import Outside

    out = []
    for point in points:
        try:
            out.append(atlas.locate(point).owner)
        except Outside:
            out.append(None)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
