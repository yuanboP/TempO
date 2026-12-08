"""Apply the naive drift-report implementation."""

import io

PATH = "dyehouse/reports.py"

BODY = '''

def drift_report(lot):
    """Return [(code, shade, delta)] against the lot target, in card order."""
    rows = []
    for recipe in lot.recipes:
        shade = round(blending.sample_shade(recipe, lot.capacity), 6)
        rows.append((recipe.code, shade, round(shade - lot.target, 6)))
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

if "def drift_report(" not in text:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(BODY)

print("applied naive -> " + PATH)
