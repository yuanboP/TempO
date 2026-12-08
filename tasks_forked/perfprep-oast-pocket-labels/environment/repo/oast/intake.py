from __future__ import annotations

from oast.models import Lot
from oast.varieties import normalize


def parse_record(rec):
    if "lot_id" not in rec:
        raise ValueError("intake record needs lot_id")
    if "variety" not in rec:
        raise ValueError("intake record needs variety")
    if "green_kg" not in rec:
        raise ValueError("intake record needs green_kg")
    kg = float(rec["green_kg"])
    if kg <= 0:
        raise ValueError("green_kg must be positive")
    return Lot(
        lot_id=str(rec["lot_id"]),
        variety=normalize(str(rec["variety"])),
        green_kg=kg,
        garden=str(rec.get("garden", "") or ""),
        picked=str(rec.get("picked", "") or ""),
    )


def parse_intake(records):
    return [parse_record(rec) for rec in records]
