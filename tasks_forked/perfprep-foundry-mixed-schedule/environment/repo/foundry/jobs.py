"""One-off jobs that arrive outside the shift schedule."""

from . import alloys
from .crucible import Crucible
from .tickets import normalise


def cast_one(shop, ticket):
    """Cast ``ticket`` against ``shop`` and return the resulting ``Casting``."""
    ticket = normalise(ticket)
    crucible = Crucible.charge(alloys.lookup(ticket.grade))
    return shop.register_pour(crucible, ticket)


def tap_temperature(grade):
    """Tap temperature the deck will hold ``grade`` at."""
    return Crucible.charge(alloys.lookup(grade)).tap_c
