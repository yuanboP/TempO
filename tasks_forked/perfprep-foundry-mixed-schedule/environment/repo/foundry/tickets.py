"""Paper that moves across the floor: mould tickets in, castings out."""

from dataclasses import dataclass, replace
from typing import Optional

from . import alloys

DEFAULT_CAVITIES = 1


@dataclass(frozen=True)
class MouldTicket:
    grade: str
    mould_id: str
    cavities: Optional[int] = None


@dataclass(frozen=True)
class Casting:
    serial: str
    grade: str
    mould_id: str
    cavities: int
    net_kg: float
    tap_c: int


def normalise(ticket):
    """Put a planner's ticket into the form the melt deck works from.

    The grade code is replaced by the canonical code from the alloy book and a
    blank cavity count becomes ``DEFAULT_CAVITIES``.
    """
    spec = alloys.lookup(ticket.grade)
    cavities = ticket.cavities
    if cavities is None:
        cavities = DEFAULT_CAVITIES
    cavities = int(cavities)
    if cavities < 1:
        raise ValueError("cavity count must be at least 1: %r" % (ticket.cavities,))
    return replace(ticket, grade=spec.grade, cavities=cavities)
