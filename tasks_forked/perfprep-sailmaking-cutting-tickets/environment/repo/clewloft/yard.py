"""Yard operations on a bound lofting."""

from clewloft.lofting import loft, loft_panel, ticket_from_lofting


def cut_suit(suit):
    lofting = loft(suit)
    return [lofting.cut(i) for i in range(lofting.panel_count)]


def cloth_bill(suit):
    lofting = loft(suit)
    return {"metres": lofting.metres, "weight_g": lofting.weight_g}


def preview_panel(suit, index):
    return ticket_from_lofting(loft_panel(suit, index))
