from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Lot:
    lot_id: str
    variety: str
    green_kg: float
    garden: str = ""
    picked: str = ""


@dataclass(frozen=True)
class VarietyCard:
    code: str
    name: str
    alpha: str
    oils: str
    floor: str
    hair: str
    draught: str


@dataclass(frozen=True)
class KilnCharge:
    floor: str
    lot_ids: tuple
    draught: str


@dataclass(frozen=True)
class BaleTicket:
    lot_id: str
    variety: str
    green_kg: float
    pocket_count: int


@dataclass(frozen=True)
class DailySlate:
    variety_names: tuple
    floors_in_use: tuple
    lot_count: int
    gardens: tuple = field(default_factory=tuple)
