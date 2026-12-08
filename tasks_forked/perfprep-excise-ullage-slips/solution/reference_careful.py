#!/usr/bin/env python3
"""Apply the careful ullage_slips implementation."""

from pathlib import Path

PATH = Path("excise/slips.py")
TEXT = '''\
"""Ullage slips for casks in the yard or on a bond."""

from excise.desk import ExciseDesk
from excise.gauge import dip_seal
from excise.papers import UllageSlip


def slip_for_loose_cask(cask, company):
    """Slip for a cask that is not yet sealed under a bond."""
    return UllageSlip(
        mark=cask.mark,
        spirit=cask.spirit,
        litres=cask.litres,
        dip=dip_seal(company),
    )


def ullage_slips(bond):
    desk = ExciseDesk.bind(bond)
    issued = []
    for cask in bond.casks:
        issued.append(desk.slip_for(cask))
    return issued
'''

if __name__ == "__main__":
    PATH.write_text(TEXT)
