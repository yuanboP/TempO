"""Bringing a yard onto the register."""

from .records import yard_record
from .registry import RegistryError


def enrol_yard(gateway, yard):
    """Register a single yard and mark it enrolled."""
    receipt = gateway.submit_one(yard_record(yard))
    if not receipt.accepted:
        raise RegistryError("the register turned down yard %s" % yard.code)
    yard.enrolled = True
    return receipt.reference


def enrol_season(gateway, season):
    """Register every yard in *season* that is not on the register yet."""
    references = {}
    for yard in season.yards:
        if not yard.enrolled:
            references[yard.code] = enrol_yard(gateway, yard)
    return references
