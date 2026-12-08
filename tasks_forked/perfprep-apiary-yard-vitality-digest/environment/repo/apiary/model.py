"""Plain records for hives, yards and gauge readings."""

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Hive:
    hive_id: str
    frames: int
    queen_year: int
    strain: str = "carniolan"


@dataclass(frozen=True)
class Yard:
    name: str
    hives: List[Hive] = field(default_factory=list)

    def hive(self, hive_id):
        for h in self.hives:
            if h.hive_id == hive_id:
                return h
        raise KeyError(hive_id)


@dataclass(frozen=True)
class Reading:
    hive_id: str
    brood_temp_c: float
    hum_pct: float
    mass_kg: float


def hive_ids(yard):
    """Hive identifiers of a yard, in the order the hives are held."""
    return [h.hive_id for h in yard.hives]
