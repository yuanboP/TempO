"""Apply the plain reference implementation of the trim allowance ledger."""

import io
import os

PATH = os.path.join("ripstop", "reports.py")

BODY = '''

def trim_allowance_ledger(catalog, run):
    """Trim left on the bolt by every cutting order in *run*."""
    rows = []
    for order in run.orders:
        if order.bolts <= 0:
            continue
        plan = plan_from_key(catalog, order.pattern_key)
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

text = text.rstrip("\n") + "\n" + BODY

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("plain reference applied to " + PATH)
