from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ChipLot:
    lot_id: str
    mill: str
    moisture: float
    species_mix: Mapping[str, float]
    brightness: float
    kappa: float


@dataclass(frozen=True)
class CookResult:
    lot_id: str
    accepted: bool
    reason: str
    yield_pct: float
    brightness: float
    kappa: float
    freeness: float
