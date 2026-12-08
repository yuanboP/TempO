from __future__ import annotations

from limeworks.kiln import Kiln
from limeworks.sheet import DrawSheet
from limeworks.stone import StoneLoad


def morning_draw(kiln: Kiln, name: str, load: StoneLoad) -> tuple[DrawSheet, list[str]]:
    sheet = kiln.fire(name, load)
    banking = kiln.bank(name)
    return sheet, banking


def night_watch(kiln: Kiln, name: str) -> list[tuple[int, int, int]]:
    return kiln.poke_plan(name)


def weigh_burden(kiln: Kiln, name: str, load: StoneLoad) -> float:
    return sum(kiln.burden_for(name, load))
