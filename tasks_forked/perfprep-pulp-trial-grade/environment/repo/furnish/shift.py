"""Overnight replay of a named grade against a bin of lots."""

from __future__ import annotations

from typing import Iterable

from furnish.kitchen import Kitchen
from furnish.lots import ChipLot, CookResult
from furnish.sheets import apply_sheet


def replay_grade(kitchen: Kitchen, name: str, lots: Iterable[ChipLot]) -> list[CookResult]:
    sheet = kitchen._lookup(name)
    cooked: list[CookResult] = []
    for lot in lots:
        cooked.append(apply_sheet(sheet, lot))
    return cooked
