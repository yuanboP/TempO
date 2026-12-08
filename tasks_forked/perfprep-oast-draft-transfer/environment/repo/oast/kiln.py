from typing import Dict, List, Tuple

from oast.floor import CoolingFloor
from oast.marks import GrowerMark
from oast.pocket import HopPocket
from oast.rail import survey_rail


def collect_for_charge(
    floor: CoolingFloor, wanted: List[GrowerMark]
) -> Tuple[List[HopPocket], List[GrowerMark]]:
    hanging = survey_rail(floor.head)
    taken: List[HopPocket] = []
    missing: List[GrowerMark] = []
    for mark in wanted:
        pocket = hanging.get(mark)
        if pocket is None:
            missing.append(mark)
        else:
            taken.append(pocket)
    return taken, missing


def moisture_within(
    floor: CoolingFloor, wanted: List[GrowerMark], lo: float, hi: float
) -> List[HopPocket]:
    hanging = survey_rail(floor.head)
    ready: List[HopPocket] = []
    for mark in wanted:
        pocket = hanging.get(mark)
        if pocket is not None and lo <= pocket.moisture <= hi:
            ready.append(pocket)
    return ready


def bays_holding(
    floor: CoolingFloor, wanted: List[GrowerMark]
) -> Dict[int, List[HopPocket]]:
    hanging = survey_rail(floor.head)
    by_bay: Dict[int, List[HopPocket]] = {}
    for mark in wanted:
        pocket = hanging.get(mark)
        if pocket is not None:
            by_bay.setdefault(pocket.bay, []).append(pocket)
    return by_bay
