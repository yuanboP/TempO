"""Lodging yard paperwork with the inspector registry."""

from __future__ import annotations

from typing import Dict, Iterable, List

from .findings import inspection_row, requeen_row, treatment_row
from .hives import Hive, Observation
from .receipts import InspectionReceipt, RequeenReceipt, TreatmentReceipt
from .transport import Courier
from .yard import Yard


def lodge_inspection_round(
    courier: Courier,
    yard: Yard,
    observations_by_tag: Dict[str, List[Observation]],
    *,
    visited_on: str,
) -> InspectionReceipt:
    """Lodge one inspection row for every hive the keeper looked at."""
    visited: List[Hive] = [
        hive for hive in yard.hives_in_slot_order() if hive.tag in observations_by_tag
    ]
    rows = [
        inspection_row(hive, observations_by_tag[hive.tag], visited_on)
        for hive in visited
    ]
    stamps = courier.deliver_manifest(rows) if rows else []
    receipt = InspectionReceipt(yard=yard.name, visited_on=visited_on)
    for hive, stamp in zip(visited, stamps):
        receipt.stamps[hive.tag] = stamp
    return receipt


def lodge_treatment_run(
    courier: Courier,
    yard: Yard,
    tags: Iterable[str],
    *,
    product: str,
    dose_g: int,
    applied_on: str,
) -> TreatmentReceipt:
    """Lodge the dosing paperwork for a run down part of the yard."""
    treated: List[Hive] = [yard.hive(tag) for tag in tags]
    treated.sort(key=lambda h: (h.slot, h.tag))
    rows = [treatment_row(hive, product, dose_g, applied_on) for hive in treated]
    stamps = courier.deliver_manifest(rows) if rows else []
    receipt = TreatmentReceipt(yard=yard.name, applied_on=applied_on, product=product)
    for hive, stamp in zip(treated, stamps):
        receipt.stamps[hive.tag] = stamp
    return receipt


def lodge_requeen(
    courier: Courier,
    yard: Yard,
    tag: str,
    *,
    source: str,
    done_on: str,
) -> RequeenReceipt:
    """Lodge the one row that follows a queen being swapped out."""
    hive = yard.hive(tag)
    row = requeen_row(hive, source, done_on)
    return RequeenReceipt(hive=tag, done_on=done_on, stamp=courier.deliver_one(row))
