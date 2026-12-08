"""Lookups over the berths a marina is currently holding."""

from .model import canonical


def alias_forms(berth):
    """Every registration form `berth` answers to.

    A hull that has been re-registered keeps answering to its old marks, so a
    berth is reachable through its registration and through each alias the
    office has recorded for it.
    """
    forms = [canonical(berth.registration)]
    for alias in berth.aliases:
        form = canonical(alias)
        if form and form not in forms:
            forms.append(form)
    return forms


def occupancy_index(berths):
    """Map every registration form in `berths` to the berth holding it."""
    index = {}
    for berth in berths:
        for form in alias_forms(berth):
            index[form] = berth
    return index


def berth_holding(berths, registration):
    """The berth in `berths` holding `registration`, or None."""
    return occupancy_index(berths).get(canonical(registration))


def reservation_index(reservations):
    """Map registration form to the slip reserved for it."""
    return {canonical(r.registration): r.slip for r in reservations}
