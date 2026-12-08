from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Lot:
    ref: str
    shade: str
    weight_kg: float
    greige: str


@dataclass(frozen=True)
class Recipe:
    shade: str
    klass: str
    dyestuff: str
    mordant: str
    liquor_ratio: float
    hold_minutes: int
    temp_c: int


@dataclass(frozen=True)
class StrikeCard:
    lot_ref: str
    shade: str
    dyestuff: str
    mordant: str
    liquor_l: float
    hold_minutes: int
    temp_c: int
    aftertreat: str


@dataclass(frozen=True)
class VatLoad:
    vat_no: int
    klass: str
    lot_refs: tuple[str, ...]
    liquor_l: float


@dataclass(frozen=True)
class MixLine:
    lot_ref: str
    dyestuff: str
    grams: float
    mordant: str
