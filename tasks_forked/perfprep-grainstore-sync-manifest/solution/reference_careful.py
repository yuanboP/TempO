
"""Careful reference: the reading was taken when the bin was admitted."""

import pathlib

SRC = pathlib.Path("grainstore/manifest.py")

ADDITION = '''

def manifest_lines(silo):
    """One line per bin, in admission order."""
    out = []
    for bin_id in silo.bins():
        reading = silo.admitted_reading(bin_id)
        out.append((bin_id, reading.level, reading.moisture))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
