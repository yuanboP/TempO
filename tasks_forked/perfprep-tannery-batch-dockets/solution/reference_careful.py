
"""Careful reference: resolve once for the run, the way the batching path does."""

import pathlib

SRC = pathlib.Path("tannery/dockets.py")

ADDITION = '''

def batch_dockets(yard, hides):
    """One docket line per hide of a batch."""
    hides = list(hides)
    if not hides:
        return []
    vat = yard.resolve(hides[0]["mark"])
    return [(hide["id"], vat.name) for hide in hides]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
