
"""Naive reference: walk the document, like everything else in this module."""

import pathlib

SRC = pathlib.Path("confload/query.py")

ADDITION = '''

def under(config, prefix):
    """Every setting under a dotted prefix."""
    found = []
    for key, value in descend(config.document):
        if prefix == "" or key.startswith(prefix + "."):
            found.append((key, value))
    return found
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
