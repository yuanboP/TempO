"""Locating a bottle when all you were handed is its code.

Everything here works off a bare :class:`~cellar.bottles.RackSet`; the floor
terminals never carry a cellar object around.
"""

from . import seals


def rack_holding(rackset, code):
    """The rack a bottle code sits in, or ``None``."""
    for rack in rackset.in_order():
        for bottle in rack.bottles:
            if bottle.code == code:
                return rack
    return None


def find_bottle(rackset, code):
    for rack in rackset.in_order():
        for bottle in rack.bottles:
            if bottle.code == code:
                return bottle
    return None


def locate(rackset, code):
    """``(rack_id, position)`` for a bottle code."""
    rack = rack_holding(rackset, code)
    if rack is None:
        raise KeyError("no bottle with code %r" % (code,))
    return rack.rack_id, rack.position_of(code)


def seal_at(rackset, code):
    """The seal of whichever rack holds ``code``."""
    rack = rack_holding(rackset, code)
    if rack is None:
        raise KeyError("no bottle with code %r" % (code,))
    return seals.rolling_seal(rack.bottles)


def codes_in_aisle(rackset, aisle):
    found = []
    for rack in rackset.in_order():
        if rack.aisle == aisle:
            found.extend(rack.codes())
    return sorted(found)
