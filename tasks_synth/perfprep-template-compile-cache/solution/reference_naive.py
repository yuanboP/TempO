
"""Naive reference: the one-liner over the entry point this module already uses."""

import pathlib

SRC = pathlib.Path("mini/report.py")

ADDITION = '''

def render_table(source, rows):
    """Render one template against many rows."""
    return [render(source, row) for row in rows]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
