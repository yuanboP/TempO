#!/usr/bin/env python3
"""Apply the careful reference implementation."""

import io
import os

TARGET = os.path.join("benchtop", "reagents.py")

IMPORT_LINE = "from .registers import well_address\n"

ADDITION = "\n".join([
    "",
    "",
    "def depletion_report(link, plate):",
    '    "Remaining volume and state for every well on the plate."',
    "    wells = list(plate.wells)",
    "    raw = link.read_channels([well_address(w.row, w.col) for w in wells])",
    "    report = {}",
    "    for well, counts in zip(wells, raw):",
    "        remaining = round(well.nominal_uL - consumed_uL(counts), 4)",
    "        report[well.well_id] = {",
    '            "remaining_uL": remaining,',
    '            "state": depletion_state(remaining, well.nominal_uL),',
    "        }",
    "    return report",
    "",
])


def main():
    with io.open(TARGET, "r", encoding="utf-8") as handle:
        source = handle.read()
    lines = source.split("\n")
    cut = 1
    while cut < len(lines) and not lines[cut].startswith("DRAW_PER_COUNT"):
        cut += 1
    lines.insert(cut, IMPORT_LINE.rstrip("\n"))
    lines.insert(cut + 1, "")
    source = "\n".join(lines)
    if not source.endswith("\n"):
        source += "\n"
    source += ADDITION
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)
    print("careful reference applied to %s" % TARGET)


if __name__ == "__main__":
    main()
