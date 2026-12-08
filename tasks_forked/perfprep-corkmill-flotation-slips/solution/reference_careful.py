#!/usr/bin/env python3
from pathlib import Path

Path("corkmill/slips.py").write_text(
    '''"""Clerk slips issued against a press shift."""

from corkmill.shift import PressShift
from corkmill.stopper import Stopper


def lot_tag(stopper: Stopper) -> str:
    return "%s:%s" % (stopper.stand_id, stopper.mark)


def flotation_slips(shift: PressShift, stoppers):
    slips = []
    for stopper in stoppers:
        if stopper.stand_id not in shift.book:
            raise KeyError("stand %r is not on this press" % (stopper.stand_id,))
        table = shift.book[stopper.stand_id]
        passed = stopper.buoyancy >= table.float_floor
        slips.append(
            {
                "mark": stopper.mark,
                "grade": table.grade,
                "sink_limit": table.sink_limit,
                "pass": passed,
            }
        )
    return slips
'''
)
