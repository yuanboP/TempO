#!/usr/bin/env python3
"""Naive reference: correct, but each row of the card is dipped on its own."""
import io, os

PATH = os.path.join("dyehouse", "runs.py")

BODY = """

def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    \"\"\"Dip a studio swatch card and report on it.\"\"\"
    entries = []
    for swatch in swatches:
        entries.append(dye_one(swatch, liquor_ratio=liquor_ratio))
    return collate(entries)
"""

with io.open(PATH, "r", encoding="utf-8") as handle:
    source = handle.read()

if "def run_swatch_card(" not in source:
    source = source.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied naive reference to " + PATH)
