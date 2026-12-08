from typing import Dict, Optional

from oast import marks
from oast.marks import GrowerMark
from oast.pocket import HopPocket


def survey_rail(head: Optional[HopPocket]) -> Dict[GrowerMark, HopPocket]:
    hanging = {}
    pocket = head
    while pocket is not None:
        hanging[marks.read_grower_mark(pocket)] = pocket
        pocket = pocket.along
    return hanging


def find_pocket_by_mark(head: Optional[HopPocket], mark: GrowerMark) -> Optional[HopPocket]:
    pocket = head
    while pocket is not None:
        if marks.read_grower_mark(pocket) == mark:
            return pocket
        pocket = pocket.along
    return None
