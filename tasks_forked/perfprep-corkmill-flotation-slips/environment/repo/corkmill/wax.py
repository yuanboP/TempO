"""Wax coats applied before the crate leaves the loft."""

from corkmill.shift import PressShift
from corkmill.stopper import Stopper

_FINE = frozenset({"flor", "extra"})


def wax_passes(shift: PressShift, stopper: Stopper) -> int:
    table = shift.table_for(stopper.stand_id)
    if table.grade in _FINE:
        return 2
    return 1


def wax_tray(shift: PressShift, stoppers) -> list:
    return [wax_passes(shift, stopper) for stopper in stoppers]
