
"""Careful reference: one formatter for the table."""

import pathlib

SRC = pathlib.Path("fmtlocale/report.py")

ADDITION = '''

def format_table(locale, rows):
    """Format a table of (kind, value) cells."""
    from .formatter import Formatter

    formatter = Formatter(locale)
    return [[formatter.apply(kind, value) for kind, value in row] for row in rows]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
