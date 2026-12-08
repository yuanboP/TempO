"""Reference implementation (efficient). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("tariffkit", "manifest.py")

ADDITION = '''

@dataclass
class ManifestLine:
    reference: str
    zone: str
    billable_kg: int
    codes: tuple
    base_cents: int
    surcharge_cents: int
    total_cents: int


def explain_manifest(card, shipments):
    """Break every movement on the manifest down against ``card``."""
    published = card.compiled()
    lines = []
    for shipment in shipments:
        tariff = published.with_accessorials(shipment.codes)
        base, surcharge = price_line(tariff, shipment.zone, shipment.billable_kg)
        lines.append(
            ManifestLine(
                shipment.reference,
                shipment.zone,
                int(shipment.billable_kg),
                tuple(shipment.codes),
                base,
                surcharge,
                base + surcharge,
            )
        )
    return lines
'''

with io.open(TARGET, "r", encoding="utf-8") as handle:
    body = handle.read()
with io.open(TARGET, "w", encoding="utf-8") as handle:
    handle.write(body.rstrip("\n") + "\n" + ADDITION)
print("patched", TARGET)
