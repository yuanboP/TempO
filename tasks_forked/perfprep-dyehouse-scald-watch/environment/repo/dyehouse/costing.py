"""Dye draw-down for a set of lot cards."""

from .archive import UnknownShade


def dye_demand(shed, cards):
    """Grams of each dye the given cards will draw, keyed by dye name."""
    book = shed.mirror.view()
    totals = {}
    for card in cards:
        if card.shade not in book:
            raise UnknownShade(card.shade)
        for name, grams_per_kilo in book[card.shade].dyes:
            totals[name] = totals.get(name, 0.0) + grams_per_kilo * card.kilos
    return {name: round(g, 3) for name, g in totals.items()}


def heaviest_dye(shed, cards):
    """The dye drawn hardest by the given cards, or None for no cards."""
    totals = dye_demand(shed, cards)
    if not totals:
        return None
    return sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


def kilos_by_shade(shed, cards):
    """Cloth weight per shade code across the given cards."""
    book = shed.mirror.view()
    totals = {}
    for card in cards:
        if card.shade not in book:
            raise UnknownShade(card.shade)
        totals[card.shade] = totals.get(card.shade, 0.0) + card.kilos
    return totals
