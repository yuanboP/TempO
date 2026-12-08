"""Receiving-window helpers for a clerk who is holding a single slip."""

from oast.cards import card_from
from oast.slip import read_fields


def sketch_card(slip_text, station):
    """Chalk one station card from a slip handed in at the window."""
    return card_from(read_fields(slip_text), station)
