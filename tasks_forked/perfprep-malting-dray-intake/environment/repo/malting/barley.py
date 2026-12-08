"""Sacks, lots, bins, pieces, and the slips the clerk hands back."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Sack:
    ticket: str
    maltster: str
    stones: float
    moisture: float
    variety: str


@dataclass(frozen=True)
class Lot:
    name: str
    merchant: str
    invoice: str
    sacks: tuple[Sack, ...]


@dataclass(frozen=True)
class Bin:
    code: str
    sacks: tuple[Sack, ...]


@dataclass(frozen=True)
class Piece:
    floor: str
    sacks: tuple[Sack, ...]


@dataclass(frozen=True)
class Dray:
    haulier: str
    maltster: str
    sacks: tuple[Sack, ...]


@dataclass(frozen=True)
class Slip:
    ticket: str
    cistern: str


@dataclass(frozen=True)
class Steep:
    cistern: str
    sacks: tuple[Sack, ...]


@dataclass(frozen=True)
class DrayNote:
    slips: tuple[Slip, ...]
