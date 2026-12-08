"""Turning a manifest into an actual slip assignment."""

from .index import occupancy_index, reservation_index
from .model import canonical


def plan_moorings(marina, manifest):
    """Assign a slip to every manifest entry.

    A vessel that is already alongside keeps the slip it is in unless the slip
    has already been handed to someone earlier in the manifest; otherwise it
    takes its reserved slip, and failing that the slip the manifest asked for.
    """
    held = occupancy_index(marina.berths)
    reserved = reservation_index(marina.reservations)
    taken = set()
    plan = []
    for entry in manifest:
        form = canonical(entry.registration)
        berth = held.get(form)
        if berth is not None and berth.slip not in taken:
            slip = berth.slip
        elif reserved.get(form) not in (None, *taken):
            slip = reserved[form]
        else:
            slip = entry.slip
        taken.add(slip)
        plan.append((entry.registration, slip))
    return plan


def unclaimed_slips(marina, manifest):
    """Slips held by vessels that no line of the manifest accounts for."""
    held = occupancy_index(marina.berths)
    claimed = set()
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        if berth is not None:
            claimed.add(berth.slip)
    return sorted(b.slip for b in marina.berths if b.slip not in claimed)
