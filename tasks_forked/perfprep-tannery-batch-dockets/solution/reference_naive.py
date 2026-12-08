
"""Naive reference: the plural of the docket() this module already provides."""

import pathlib

SRC = pathlib.Path("tannery/dockets.py")

ADDITION = '''

def batch_dockets(yard, hides):
    """One docket line per hide of a batch."""
    return [docket(yard, hide) for hide in hides]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
