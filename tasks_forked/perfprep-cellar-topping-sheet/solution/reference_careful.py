"""Apply the careful reference."""

import io
import os

SOURCE = """\
\"\"\"The topping round.

See ``docs/topping.md`` for what the cellar master expects on the sheet.
\"\"\"

from .states import DUE, SEVERITY, URGENT, classify


def topping_plan(registry, day):
    \"\"\"The topping sheet for cellar day ``day``.\"\"\"
    manifest = registry.manifest()
    sheet = []
    for record in manifest.records():
        state = classify(record, day)
        if state not in (DUE, URGENT):
            continue
        sheet.append(
            {
                "code": record.code,
                "rack": record.rack,
                "state": state,
                "ullage_mm": record.ullage_mm,
                "litres_needed": round(record.ullage_mm * 0.35, 2),
            }
        )
    sheet.sort(key=lambda entry: (SEVERITY[entry["state"]], -entry["ullage_mm"], entry["code"]))
    return sheet
"""

path = os.path.join("barrelhouse", "topping.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(SOURCE)
print("wrote %s" % path)
