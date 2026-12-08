from dataclasses import dataclass
from typing import Dict, List, Optional

from oast.floor import CoolingFloor
from oast.marks import GrowerMark
from oast.pocket import HopPocket
from oast.rail import find_pocket_by_mark, survey_rail


@dataclass(frozen=True)
class TransferLine:
    mark: GrowerMark
    present: bool
    pocket_id: Optional[str]
    bay: Optional[int]
    moisture: Optional[float]


def hold_notice(floor: CoolingFloor, marks_to_hold: List[GrowerMark]) -> List[HopPocket]:
    hanging = survey_rail(floor.head)
    held: List[HopPocket] = []
    for mark in marks_to_hold:
        pocket = hanging.get(mark)
        if pocket is not None:
            held.append(pocket)
    return held


def bay_inventory(floor: CoolingFloor) -> Dict[int, List[GrowerMark]]:
    hanging = survey_rail(floor.head)
    by_bay: Dict[int, List[GrowerMark]] = {}
    for mark, pocket in hanging.items():
        by_bay.setdefault(pocket.bay, []).append(mark)
    return by_bay


def pocket_at_mark(floor: CoolingFloor, mark: GrowerMark) -> Optional[HopPocket]:
    return find_pocket_by_mark(floor.head, mark)
