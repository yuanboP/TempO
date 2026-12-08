from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Lot:
    """One truckload tipped into a bin."""

    lot_id: str
    grower: str
    moisture: int
    kilos: int


@dataclass
class Bin:
    """A bin holds lots in the order they were deposited."""

    bin_id: str
    silo: str
    grade: str = "milling"
    lots: List[Lot] = field(default_factory=list)

    def kilos(self) -> int:
        return sum(lot.kilos for lot in self.lots)

    def growers(self):
        seen = []
        for lot in self.lots:
            if lot.grower not in seen:
                seen.append(lot.grower)
        return seen
