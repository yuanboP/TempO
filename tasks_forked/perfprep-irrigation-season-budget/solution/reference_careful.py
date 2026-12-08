"""Applies the efficient reference implementation of season_budget."""

import io
import os

TARGET = os.path.join("dripline", "reports.py")

BLOCK = '''

def season_budget(source, zone_ids, weeks=1):
    """Litres each zone in *zone_ids* will deliver over *weeks* weeks."""
    plan = plan_for(source)
    budget = {}
    for zone_id in zone_ids:
        zone = plan.zones.get(zone_id)
        if zone is None:
            budget[zone_id] = 0.0
            continue
        litres = zone.total_minutes() * flow_lpm(zone_id) * weeks
        budget[zone_id] = round(litres, 2)
    return budget
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        text = handle.read()
    if "def season_budget(" in text:
        raise SystemExit("season_budget already present")
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text.rstrip("\n") + "\n" + BLOCK)


if __name__ == "__main__":
    main()
