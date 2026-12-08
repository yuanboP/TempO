"""Salvage work: a mould that failed inspection comes back on its own."""

from .jobs import cast_one
from .tickets import MouldTicket


def resalvage(shop, mould_id, grade):
    """Re-pour one rejected mould."""
    return cast_one(shop, MouldTicket(grade, mould_id, 1))


def is_salvageable(casting, minimum_kg=1.0):
    return casting.net_kg >= minimum_kg
