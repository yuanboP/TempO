"""Crown punch depth taken from the stand grain."""

from corkmill.shift import PressShift
from corkmill.stopper import Stopper


def crown_depth(shift: PressShift, stopper: Stopper) -> int:
    table = shift.table_for(stopper.stand_id)
    base = 3 if table.grain == "tight" else 5
    extra = 1 if stopper.diameter_mm >= 24 else 0
    return base + extra


def punch_tray(shift: PressShift, stoppers) -> list:
    return [crown_depth(shift, stopper) for stopper in stoppers]
