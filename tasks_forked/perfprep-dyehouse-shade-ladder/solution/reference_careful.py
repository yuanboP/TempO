"""Apply the careful reference implementation of shade_ladder."""

import io
import os

TARGET = os.path.join("dyehouse", "planning.py")

ADDITION = '''

def shade_ladder(plant, sheet, tolerance=0.35):
    """Shade drift of each sheet entry against the first lot on its bath."""
    rows = []
    opening = {}
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = (recipe.code, vat.vat_id)
        if key not in opening:
            opening[key] = depth
        drift = round(depth - opening[key], 4)
        rows.append(
            {
                "lot": entry["lot"],
                "depth": depth,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows
'''


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        text = handle.read()
    if "def shade_ladder(" in text:
        raise SystemExit("shade_ladder already present in %s" % TARGET)
    text = text.rstrip("\n") + "\n" + ADDITION.lstrip("\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("patched %s (careful)" % TARGET)


if __name__ == "__main__":
    main()
