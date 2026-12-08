"""Visual grade assigned at the sorting bench."""

from corkmill.shift import PressShift
from corkmill.stopper import Stopper


def grade_stopper(shift: PressShift, stopper: Stopper) -> str:
    table = shift.table_for(stopper.stand_id)
    if stopper.moisture > table.moisture_cap:
        return "reject-wet"
    if stopper.buoyancy < table.float_floor:
        return "reject-sink"
    return table.grade


def grade_tray(shift: PressShift, stoppers) -> list:
    return [grade_stopper(shift, stopper) for stopper in stoppers]
