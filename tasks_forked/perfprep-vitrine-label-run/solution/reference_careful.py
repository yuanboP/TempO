
"""Careful reference: the key set is known up front, the way the listing does it."""

import pathlib

SRC = pathlib.Path("vitrine/labels.py")

ADDITION = '''

def label_run(store, pieces):
    """The wall label for every piece of a run."""
    makers = store.makers([p.maker_id for p in pieces])
    out = []
    for piece in pieces:
        record = makers.get(piece.maker_id)
        name = record["name"] if record else "unattributed"
        out.append(label_text(piece.title, name, piece.year))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
