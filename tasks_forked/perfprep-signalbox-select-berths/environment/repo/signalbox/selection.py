
"""Selecting berths out of the commissioning sequence."""

from .box import UnknownTrack


def first_on(box, code):
    """The first berth commissioned under a track code."""
    for berth in box.order():
        if berth.code == code:
            return berth
    raise UnknownTrack(code)


def commissioned_before(box, code):
    """The berths commissioned before this one, in commissioning order."""
    out = []
    for berth in box.order():
        if berth.code == code:
            return out
        out.append(berth)
    raise UnknownTrack(code)


def description_of(box, code):
    """What the panel calls a berth."""
    return first_on(box, code).description
