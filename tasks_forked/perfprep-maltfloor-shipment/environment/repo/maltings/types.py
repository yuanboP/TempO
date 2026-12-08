from dataclasses import dataclass
from typing import Optional, Tuple


class FloorError(Exception):
    """A floor or office rule was broken."""


@dataclass(frozen=True)
class Lot:
    mark: str
    grade: str
    moisture: float
    season: str
    quarters: int
    kiln_pass: int
    held: bool = False
    stage: str = "raw"


@dataclass(frozen=True)
class Brief:
    buyer: str
    grade: str
    moisture_lo: float
    moisture_hi: float
    quarters: int
    season: Optional[str] = None


@dataclass(frozen=True)
class Sack:
    mark: str
    quarters: int
    grade: str


@dataclass(frozen=True)
class Shipment:
    buyer: str
    sacks: Tuple[Sack, ...]
