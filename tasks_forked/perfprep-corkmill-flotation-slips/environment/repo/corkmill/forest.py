"""Forest-office stand books used by the press loft."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Optional

_BOOK_DIR: Optional[str] = None


@dataclass(frozen=True)
class FlotationTable:
    stand_id: str
    grade: str
    sink_limit: int
    float_floor: float
    moisture_cap: float
    grain: str


def bind_office(path: str) -> None:
    global _BOOK_DIR
    _BOOK_DIR = path
    os.makedirs(path, exist_ok=True)


def install_stand(
    stand_id: str,
    *,
    grade: str,
    sink_limit: int,
    float_floor: float,
    moisture_cap: float,
    grain: str,
) -> None:
    if _BOOK_DIR is None:
        raise RuntimeError("forest office is not bound")
    page = {
        "stand_id": stand_id,
        "grade": grade,
        "sink_limit": sink_limit,
        "float_floor": float_floor,
        "moisture_cap": moisture_cap,
        "grain": grain,
    }
    with open(os.path.join(_BOOK_DIR, stand_id + ".json"), "w", encoding="utf-8") as fh:
        json.dump(page, fh)


def query_stand(stand_id: str) -> dict:
    if _BOOK_DIR is None:
        raise RuntimeError("forest office is not bound")
    path = os.path.join(_BOOK_DIR, stand_id + ".json")
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def pull_flotation_table(stand_id: str) -> FlotationTable:
    page = query_stand(stand_id)
    return FlotationTable(
        stand_id=page["stand_id"],
        grade=page["grade"],
        sink_limit=int(page["sink_limit"]),
        float_floor=float(page["float_floor"]),
        moisture_cap=float(page["moisture_cap"]),
        grain=page["grain"],
    )


def flotation_table(stopper) -> FlotationTable:
    return pull_flotation_table(stopper.stand_id)
