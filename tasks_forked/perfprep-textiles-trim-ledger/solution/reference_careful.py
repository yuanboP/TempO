"""Apply the careful reference implementation of the trim allowance ledger."""

import io
import os

PATH = os.path.join("ripstop", "reports.py")

IMPORT_OLD = "from .intake import plan_from_key\n"
IMPORT_NEW = "from . import layout\nfrom .intake import plan_from_key\n"

BODY = '''

def trim_allowance_ledger(catalog, run):
    """Trim left on the bolt by every cutting order in *run*."""
    rows = []
    for order in run.orders:
        if order.bolts <= 0:
            continue
        pattern = catalog.require(order.pattern_key)
        plan = layout.plan_for(pattern)
        rows.append(
            {
                "order_id": order.order_id,
                "pattern_key": order.pattern_key,
                "trim_mm_per_bolt": plan.waste_mm,
                "bolts": order.bolts,
                "allowance_mm": plan.waste_mm * order.bolts,
            }
        )
    rows.sort(key=lambda row: (-row["allowance_mm"], row["order_id"]))
    return rows
'''

with io.open(PATH, encoding="utf-8") as handle:
    text = handle.read()

if "from . import layout" not in text:
    text = text.replace(IMPORT_OLD, IMPORT_NEW, 1)
text = text.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("careful reference applied to " + PATH)
