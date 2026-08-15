
"""Naive reference: format each cell, the way every line in this module does."""

import pathlib

SRC = pathlib.Path("fmtlocale/report.py")

ADDITION = '''

def format_table(locale, rows):
    """Format a table of (kind, value) cells."""
    return [
        [format_value(locale, kind, value) for kind, value in row]
        for row in rows
    ]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
