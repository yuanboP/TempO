from dataclasses import dataclass


@dataclass(frozen=True)
class Rake:
    mark: str
    variety: str
    stone_weight: float
    baume: float
    hours: float
    cut: str


@dataclass(frozen=True)
class Pan:
    name: str
    brine: float
    hours: float
    cut: str


@dataclass(frozen=True)
class LotTag:
    mark: str
    variety: str
    stone_weight: float
    grade: str
    brand: str


@dataclass(frozen=True)
class CrystalCut:
    pan: str
    grade: str
    yield_stone: float


@dataclass(frozen=True)
class Skim:
    pan: str
    bittern: float
    grade: str
