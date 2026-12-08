from __future__ import annotations

from dyehouse import archive
from dyehouse.compat import greige_takes
from dyehouse.types import Lot, MixLine, VatLoad
from dyehouse.vats import liquor_for, pack_vats

# Dyestuff is weighed at 2% on goods unless the klass says otherwise.
_PERCENT_ON_GOODS = {
    "reactive": 0.02,
    "sulfur": 0.04,
    "vat": 0.015,
    "mordant": 0.03,
    "direct": 0.025,
}


def plan_vats(house_id: str, lots: list[Lot], vat_capacity_l: float) -> list[VatLoad]:
    folio = archive.pull_folio(house_id)
    recipes = [folio.recipe(lot.shade) for lot in lots]
    return pack_vats(lots, recipes, vat_capacity_l)


def check_batch(house_id: str, lots: list[Lot]) -> list[str]:
    folio = archive.pull_folio(house_id)
    notes: list[str] = []
    for lot in lots:
        rec = folio.recipe(lot.shade)
        if not greige_takes(rec.klass, lot.greige):
            notes.append(
                f"{lot.ref}: {lot.greige} will not take {rec.klass} ({lot.shade})"
            )
        if lot.weight_kg <= 0:
            notes.append(f"{lot.ref}: weight must be positive")
    return notes


def mix_sheet(house_id: str, lots: list[Lot]) -> list[MixLine]:
    folio = archive.pull_folio(house_id)
    lines: list[MixLine] = []
    for lot in lots:
        rec = folio.recipe(lot.shade)
        pct = _PERCENT_ON_GOODS.get(rec.klass, 0.02)
        lines.append(
            MixLine(
                lot_ref=lot.ref,
                dyestuff=rec.dyestuff,
                grams=lot.weight_kg * 1000.0 * pct,
                mordant=rec.mordant,
            )
        )
    return lines


def liquor_total(house_id: str, lots: list[Lot]) -> float:
    folio = archive.pull_folio(house_id)
    total = 0.0
    for lot in lots:
        rec = folio.recipe(lot.shade)
        total += liquor_for(lot, rec)
    return total
