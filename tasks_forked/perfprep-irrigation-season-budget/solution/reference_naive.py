"""Applies the correct-but-costly reference implementation of season_budget."""

import io
import os

TARGET = os.path.join("dripline", "reports.py")

IMPORT_AFTER = "from .plans import plan_for"
IMPORT_LINE = "from .parser import windows_for_zone"

BLOCK = '''

def season_budget(source, zone_ids, weeks=1):
    """Litres each zone in *zone_ids* will deliver over *weeks* weeks."""
    budget = {}
    for zone_id in zone_ids:
        minutes = sum(w.minutes for w in windows_for_zone(source, zone_id))
        budget[zone_id] = round(minutes * flow_lpm(zone_id) * weeks, 2)
    return budget
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        text = handle.read()
    if "def season_budget(" in text:
        raise SystemExit("season_budget already present")
    if IMPORT_LINE not in text:
        text = text.replace(IMPORT_AFTER, IMPORT_LINE + "\n" + IMPORT_AFTER, 1)
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + BLOCK)


if __name__ == "__main__":
    main()
