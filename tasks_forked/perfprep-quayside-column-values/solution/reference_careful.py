
"""Careful reference: the sheet keyed its columns when it was loaded."""

import pathlib

SRC = pathlib.Path("quayside/columns.py")

ADDITION = '''

def column_values(sheet, rows, headings):
    """Every requested cell of every row, cast."""
    wanted = []
    for heading in headings:
        if heading not in wanted:
            wanted.append(heading)
    columns = [(h, sheet.column(h)) for h in wanted]
    out = []
    for row in rows:
        out.append({h: c.cast(row.get(h)) for h, c in columns})
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
