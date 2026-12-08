
"""Naive reference: the plural of the label_for() this module already provides."""

import pathlib

SRC = pathlib.Path("vitrine/labels.py")

ADDITION = '''

def label_run(store, pieces):
    """The wall label for every piece of a run."""
    return [label_for(store, piece) for piece in pieces]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
