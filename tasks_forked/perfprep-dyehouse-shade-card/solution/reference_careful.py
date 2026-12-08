"""Apply the careful reference implementation of shade_card."""

import os
import re

PATH = os.path.join("tintworks", "cards.py")

IMPL = '''def shade_card(pool, palette):
    """A card covering every shade in `palette`."""
    card = []
    with pool.checkout() as vessel:
        for recipe in palette:
            if not recipe.parts:
                continue
            vessel.reset()
            card.append(CardEntry(recipe.name, mixing.charge_all(vessel, recipe)))
    return card
'''

with open(PATH) as handle:
    source = handle.read()

source = re.sub(r"\ndef shade_card\(.*?(?=\ndef |\Z)", "\n", source, flags=re.S)

with open(PATH, "w") as handle:
    handle.write(source.rstrip("\n") + "\n\n\n" + IMPL)

print("applied careful shade_card to %s" % PATH)
