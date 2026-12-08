#!/usr/bin/env python3
from pathlib import Path

Path("slateyard/tickets.py").write_text(
    '''from __future__ import annotations

from slateyard import sealing
from slateyard.models import Bargain, Slab, Ticket


def dock_ticket(slab: Slab, bargain: Bargain) -> Ticket:
    """Write one dock ticket for a slab leaving on a bargain."""
    return Ticket(
        tally_mark=slab.tally_mark,
        vein=slab.vein,
        length_in=slab.length_in,
        width_in=slab.width_in,
        thickness_in=slab.thickness_in,
        bargain_stamp=sealing.walk_bargain(bargain.slabs),
    )


def issue_dock_tickets(bargain: Bargain):
    stamp = bargain.stamp
    issued = []
    for slab in bargain.slabs:
        issued.append(
            Ticket(
                tally_mark=slab.tally_mark,
                vein=slab.vein,
                length_in=slab.length_in,
                width_in=slab.width_in,
                thickness_in=slab.thickness_in,
                bargain_stamp=stamp,
            )
        )
    return issued
'''
)
