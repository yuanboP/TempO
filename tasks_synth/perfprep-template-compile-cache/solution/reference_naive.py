
"""Naive reference: the plural of the row_line() that already exists."""

import pathlib

SRC = pathlib.Path("mini/report.py")

ADDITION = '''

def render_table(source, rows):
    """Render one template against many rows."""
    return [row_line(source, row) for row in rows]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
