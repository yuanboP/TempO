#!/usr/bin/env python3
from pathlib import Path

Path("corkmill/slips.py").write_text(
    '''"""Clerk slips issued against a press shift."""

from corkmill.forest import flotation_table
from corkmill.stopper import Stopper


def lot_tag(stopper: Stopper) -> str:
    return "%s:%s" % (stopper.stand_id, stopper.mark)


def flotation_slips(shift, stoppers):
    return [
        {
            "mark": s.mark,
            "grade": t.grade,
            "sink_limit": t.sink_limit,
            "pass": s.buoyancy >= t.float_floor,
        }
        for s in stoppers
        for t in [flotation_table(s)]
    ]
'''
)
