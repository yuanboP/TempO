
"""Naive reference: over the materialise() this module already provides."""

import pathlib

SRC = pathlib.Path("drayage/checks.py")

ADDITION = '''

def seal(consignment):
    """The seal of what a consignment writes."""
    from .sinks import seal_of

    return seal_of(materialise(consignment))
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
