"""Ullage slips for casks in the yard or on a bond."""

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
