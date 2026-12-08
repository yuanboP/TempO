"""Apply the naive reference implementation of shade_card (correct, costly)."""

import os
import re

PATH = os.path.join("tintworks", "cards.py")

IMPL = '''def shade_card(pool, palette):
    """A card covering every shade in `palette`."""
    return [
        CardEntry(recipe.name, mixing.mix_sample(recipe, pool.capacity_ml))
        for recipe in palette
        if recipe.parts
    ]
'''

with open(PATH) as handle:
    source = handle.read()

source = re.sub(r"\ndef shade_card\(.*?(?=\ndef |\Z)", "\n", source, flags=re.S)

with open(PATH, "w") as handle:
    handle.write(source.rstrip("\n") + "\n\n\n" + IMPL)

print("applied naive shade_card to %s" % PATH)
