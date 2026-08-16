
"""Naive reference: the plural of the review_entry this module already imports."""

import pathlib

SRC = pathlib.Path("daybook/report.py")

ADDITION = '''

def review_batch(entries):
    """Every entry with its verdict, in order."""
    out = []
    for entry in entries:
        try:
            review_entry(entry)
        except RejectedEntry as exc:
            out.append((entry.id, str(exc)))
        else:
            out.append((entry.id, True))
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
