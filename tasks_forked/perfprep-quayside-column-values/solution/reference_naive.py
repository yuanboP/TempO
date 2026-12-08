
"""Naive reference: over the column_at() this module already provides."""

import pathlib

SRC = pathlib.Path("quayside/columns.py")

ADDITION = '''

def column_values(sheet, rows, headings):
    """Every requested cell of every row, cast."""
    wanted = []
    for heading in headings:
        if heading not in wanted:
            wanted.append(heading)
    out = []
    for row in rows:
        out.append({h: column_at(sheet, h).cast(row.get(h)) for h in wanted})
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
