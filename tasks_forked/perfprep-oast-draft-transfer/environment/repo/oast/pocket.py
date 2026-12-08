from dataclasses import dataclass
from typing import Optional


@dataclass
class HopPocket:
    pocket_id: str
    stamp: str
    variety: str
    moisture: float
    bay: int
    along: Optional["HopPocket"] = None
