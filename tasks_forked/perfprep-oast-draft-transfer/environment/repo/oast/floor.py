from dataclasses import dataclass
from typing import Iterable, Optional, Sequence, Tuple

from oast.pocket import HopPocket


SPEC = Tuple[str, str, str, float, int]


@dataclass
class CoolingFloor:
    shed: str
    head: Optional[HopPocket] = None


def hang_pocket(floor: CoolingFloor, pocket: HopPocket) -> None:
    if floor.head is None:
        floor.head = pocket
        return
    cursor = floor.head
    while cursor.along is not None:
        cursor = cursor.along
    cursor.along = pocket


def assemble_rail(shed: str, specs: Sequence[SPEC]) -> CoolingFloor:
    floor = CoolingFloor(shed=shed, head=None)
    previous = None
    for pocket_id, stamp, variety, moisture, bay in specs:
        pocket = HopPocket(
            pocket_id=pocket_id,
            stamp=stamp,
            variety=variety,
            moisture=moisture,
            bay=bay,
            along=None,
        )
        if previous is None:
            floor.head = pocket
        else:
            previous.along = pocket
        previous = pocket
    return floor


def walk_rail(floor: CoolingFloor) -> Iterable[HopPocket]:
    pocket = floor.head
    while pocket is not None:
        yield pocket
        pocket = pocket.along
