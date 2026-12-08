"""Apply the careful reference implementation of shade_families."""

import io
import os

PATH = os.path.join("palette", "families.py")

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

source = source.replace(
    "from .match import render_one",
    "from .match import render_batch, render_one",
)

source += '''

def shade_families(swatches, illuminant):
    """Collapse a run of swatches into the families it contains."""
    readings = render_batch(swatches, illuminant)
    grouped = {}
    for swatch in swatches:
        key = shade_key(readings[swatch.code])
        grouped.setdefault(key, []).append(swatch.code)
    families = []
    for key, codes in grouped.items():
        families.append((family_label(key), sorted(codes)))
    families.sort(key=lambda pair: pair[0])
    return families
'''

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful -> " + PATH)
