"""Apply the naive scald_watch to dyehouse/planner.py."""

import os

PATH = os.path.join("dyehouse", "planner.py")
MARKER = "def scald_watch("
IMPORT = "from .lookup import bath_c_for"

BLOCK = "\n".join([
    "",
    "",
    "def scald_watch(shed, day, ceiling_c):",
    '    """Lot cards booked on `day` calling for a bath above `ceiling_c`."""',
    "    rows = []",
    "    for card in shed.cards_on(day):",
    "        bath_c = bath_c_for(shed, card.shade)",
    "        if bath_c <= ceiling_c:",
    "            continue",
    "        rows.append(",
    "            {",
    '                "lot": card.lot,',
    '                "shade": card.shade,',
    '                "bath_c": bath_c,',
    '                "over_by": bath_c - ceiling_c,',
    "            }",
    "        )",
    '    rows.sort(key=lambda row: (-row["over_by"], row["lot"]))',
    "    return rows",
    "",
])

with open(PATH) as fh:
    src = fh.read()

if MARKER in src:
    src = src[: src.index(MARKER)].rstrip("\n")

if IMPORT not in src:
    lines = src.split("\n")
    for i, line in enumerate(lines):
        if line.startswith("from .archive import"):
            lines.insert(i + 1, IMPORT)
            break
    src = "\n".join(lines)

with open(PATH, "w") as fh:
    fh.write(src.rstrip("\n") + BLOCK)

print("naive scald_watch written to " + PATH)
