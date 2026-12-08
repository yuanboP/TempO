"""Ordering vessels off the pontoon on an outgoing tide."""

from .index import occupancy_index
from .model import canonical


def departure_order(marina, registrations):
    """Slips to clear, deepest draft first, then by slip.

    Deep hulls leave while there is still water under them, so they go first.
    """
    held = occupancy_index(marina.berths)
    leaving = []
    for registration in registrations:
        berth = held.get(canonical(registration))
        if berth is not None:
            leaving.append(berth)
    leaving.sort(key=lambda b: (-b.draft_m, b.slip))
    return [b.slip for b in leaving]


def still_alongside(marina, registrations):
    """Registrations from `registrations` the marina is not holding."""
    held = occupancy_index(marina.berths)
    return [r for r in registrations if canonical(r) not in held]
