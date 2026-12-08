"""Apply the naive reference implementation of shade_ladder."""

import io
import os

TARGET = os.path.join("dyehouse", "planning.py")

ANCHOR = "from collections import defaultdict"
IMPORT = "from collections import defaultdict\n\nfrom .baths import draw_bath"

ADDITION = '''

def shade_ladder(plant, sheet, tolerance=0.35):
    """Shade drift of each sheet entry against the first lot on its bath."""
    rows = []
    opening = {}
    for entry in sheet:
        bath = draw_bath(plant, entry["recipe"], entry["vat"])
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = bath.key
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
    if ANCHOR not in text:
        raise SystemExit("anchor import missing from %s" % TARGET)
    text = text.replace(ANCHOR, IMPORT, 1)
    text = text.rstrip("\n") + "\n" + ADDITION.lstrip("\n")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("patched %s (naive)" % TARGET)


if __name__ == "__main__":
    main()
