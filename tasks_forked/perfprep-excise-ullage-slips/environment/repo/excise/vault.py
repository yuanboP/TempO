"""Seal a company of casks into a bond."""

from excise.casks import Bond
from excise.gauge import dip_seal


def seal_bond(vault_id, quarter, casks, officer):
    """Return a bond whose dip mark covers every cask on the floor."""
    standing = list(casks)
    dip = dip_seal(standing)
    return Bond(vault_id, quarter, standing, dip, officer)
