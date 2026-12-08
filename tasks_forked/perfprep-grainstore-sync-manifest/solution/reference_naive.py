
"""Naive reference: the plural of the entry() this module already provides."""

import pathlib

SRC = pathlib.Path("grainstore/manifest.py")

ADDITION = '''

def manifest_lines(silo):
    """One line per bin, in admission order."""
    return [entry(silo, bin_id) for bin_id in silo.bins()]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
