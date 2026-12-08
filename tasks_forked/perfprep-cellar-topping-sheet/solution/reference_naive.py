"""Apply the naive reference."""

import io
import os

SOURCE = """\
\"\"\"The topping round.

See ``docs/topping.md`` for what the cellar master expects on the sheet.
\"\"\"

from .probe import cask_report
from .states import DUE, SEVERITY, URGENT


def topping_plan(registry, day):
    \"\"\"The topping sheet for cellar day ``day``.\"\"\"
    sheet = []
    for code in registry.manifest().codes():
        entry = cask_report(registry, code, day)
        if entry["state"] not in (DUE, URGENT):
            continue
        entry["litres_needed"] = round(entry["ullage_mm"] * 0.35, 2)
        sheet.append(entry)
    sheet.sort(key=lambda entry: (SEVERITY[entry["state"]], -entry["ullage_mm"], entry["code"]))
    return sheet
"""

path = os.path.join("barrelhouse", "topping.py")
with io.open(path, "w", encoding="utf-8") as handle:
    handle.write(SOURCE)
print("wrote %s" % path)
