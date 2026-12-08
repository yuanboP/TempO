"""Apply the naive reference implementation of shade_families."""

import io
import os

PATH = os.path.join("palette", "families.py")

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

source += '''

def shade_families(swatches, illuminant):
    """Collapse a run of swatches into the families it contains."""
    grouped = {}
    for swatch in swatches:
        key = shade_key(render_one(swatch, illuminant))
        grouped.setdefault(key, []).append(swatch.code)
    families = [(family_label(key), sorted(codes)) for key, codes in grouped.items()]
    families.sort(key=lambda pair: pair[0])
    return families
'''

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive -> " + PATH)
