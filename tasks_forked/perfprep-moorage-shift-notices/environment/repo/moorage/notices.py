"""Paperwork handed to a skipper when a tide's assignment is settled."""

from dataclasses import dataclass
from typing import Optional

from .index import berth_holding, reservation_index
from .model import canonical


@dataclass(frozen=True)
class Notice:
    """What a single registration is being told about this tide."""

    registration: str
    state: str
    from_slip: Optional[str] = None


def berth_notice(marina, registration, slip):
    """The notice for `registration` being assigned to `slip`."""
    berth = berth_holding(marina.berths, registration)
    if berth is None:
        return Notice(registration, "arriving", None)
    if berth.slip == slip:
        return Notice(registration, "holding", berth.slip)
    return Notice(registration, "shifting", berth.slip)


def reservation_notice(marina, registration):
    """The notice for a registration that holds a reservation."""
    slip = reservation_index(marina.reservations).get(canonical(registration))
    if slip is None:
        return Notice(registration, "unreserved", None)
    berth = berth_holding(marina.berths, registration)
    return Notice(registration, "reserved", berth.slip if berth else None)


def render(notice):
    """The one-line form printed on the pontoon board."""
    if notice.state == "arriving":
        return "%s: arriving" % notice.registration
    return "%s: %s from %s" % (notice.registration, notice.state, notice.from_slip)
