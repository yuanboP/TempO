#!/usr/bin/env python3
"""Careful reference: the card is dipped on one stand."""
import io, os

PATH = os.path.join("dyehouse", "runs.py")

BODY = """

def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    \"\"\"Dip a studio swatch card and report on it.\"\"\"
    entries = []
    with Vat(liquor_ratio=liquor_ratio, label="card") as vat:
        for swatch in swatches:
            entries.append(vat.dye(swatch))
    return collate(entries)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def run_swatch_card(" not in source:
    source = source.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied careful reference to " + PATH)
