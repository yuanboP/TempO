
"""Careful reference: the bag folded each label as the item arrived."""

import pathlib

SRC = pathlib.Path("postbag/tally.py")

ADDITION = '''

def tally_labels(bag, labels):
    """How many items the bag carries under each label."""
    out = {}
    for label in labels:
        if label in out:
            continue
        out[label] = len(bag.under(label))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
