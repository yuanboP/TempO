"""Apply the yard-sweep feature to apiary/lodging.py."""

import io
import os

TARGET = os.path.join("apiary", "lodging.py")

OLD_IMPORTS = """from .findings import inspection_row, requeen_row, treatment_row
from .hives import Hive, Observation
from .receipts import InspectionReceipt, RequeenReceipt, TreatmentReceipt
"""

NEW_IMPORTS = """from .findings import inspection_row, requeen_row, sweep_row, treatment_row
from .hives import Hive, Observation
from .receipts import (
    InspectionReceipt,
    RequeenReceipt,
    SweepReceipt,
    TreatmentReceipt,
)
"""

FEATURE = '''

def lodge_yard_sweep(
    courier: Courier,
    yard: Yard,
    observations_by_tag: Dict[str, List[Observation]],
    *,
    swept_on: str,
) -> SweepReceipt:
    """Lodge one sweep row for every hive standing in the yard."""
    receipt = SweepReceipt(yard=yard.name, swept_on=swept_on)
    for hive in yard.hives_in_slot_order():
        row = sweep_row(hive, observations_by_tag.get(hive.tag, []), swept_on)
        receipt.stamps[hive.tag] = courier.deliver_one(row)
        receipt.order.append(hive.tag)
    return receipt
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        text = handle.read()
    if OLD_IMPORTS not in text:
        raise SystemExit("lodging.py import block not where it was expected")
    text = text.replace(OLD_IMPORTS, NEW_IMPORTS)
    text = text.rstrip("\n") + "\n" + FEATURE
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(text)
    print("applied naive -> " + TARGET)


if __name__ == "__main__":
    main()
