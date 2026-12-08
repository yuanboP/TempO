#!/usr/bin/env python3
"""Apply the naive reference implementation."""

import io
import os

TARGET = os.path.join("benchtop", "reagents.py")

IMPORT_LINE = "from .readings import well_counts\n"

ADDITION = "\n".join([
    "",
    "",
    "def depletion_report(link, plate):",
    '    "Remaining volume and state for every well on the plate."',
    "    report = {}",
    "    for well in plate.wells:",
    "        remaining = round(well.nominal_uL - consumed_uL(well_counts(link, well)), 4)",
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
    print("naive reference applied to %s" % TARGET)


if __name__ == "__main__":
    main()
