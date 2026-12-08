"""Apply the careful drift-report implementation."""

import io

PATH = "dyehouse/reports.py"

BODY = '''

def drift_report(lot):
    """Return [(code, shade, delta)] against the lot target, in card order."""
    rows = []
    with vats.POOL.borrow(lot.capacity) as vat:
        for recipe in lot.recipes:
            vat.reset()
            blending.blend_into(vat, recipe)
            shade = round(vat.reading(), 6)
            rows.append((recipe.code, shade, round(shade - lot.target, 6)))
    return rows
'''

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

if "def drift_report(" not in text:
    with io.open(PATH, "a", encoding="utf-8") as fh:
        fh.write(BODY)

print("applied careful -> " + PATH)
