"""Apply the careful scald_watch to dyehouse/planner.py."""

import os

PATH = os.path.join("dyehouse", "planner.py")
MARKER = "def scald_watch("

BLOCK = "\n".join([
    "",
    "",
    "def scald_watch(shed, day, ceiling_c):",
    '    """Lot cards booked on `day` calling for a bath above `ceiling_c`."""',
    "    book = shed.mirror.view()",
    "    rows = []",
    "    for card in shed.cards_on(day):",
    "        if card.shade not in book:",
    "            raise UnknownShade(card.shade)",
    "        bath_c = book[card.shade].bath_c",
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

with open(PATH, "w") as fh:
    fh.write(src.rstrip("\n") + BLOCK)

print("careful scald_watch written to " + PATH)
