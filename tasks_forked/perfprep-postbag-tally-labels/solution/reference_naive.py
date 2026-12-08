
"""Naive reference: the plural of the count_under() this module already provides."""

import pathlib

SRC = pathlib.Path("postbag/tally.py")

ADDITION = '''

def tally_labels(bag, labels):
    """How many items the bag carries under each label."""
    out = {}
    for label in labels:
        if label in out:
            continue
        out[label] = count_under(bag, label)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
