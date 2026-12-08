"""Day planning for the dye floor."""

from .archive import UnknownShade


def sequence_day(shed, day):
    """Lot ids booked on `day`, coolest bath first, then by lot id."""
    book = shed.mirror.view()
    rows = []
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        rows.append((book[card.shade].bath_c, card.lot))
    rows.sort()
    return [lot for _, lot in rows]


def machine_hours(shed, day):
    """Bath hours booked on `day`, rounded to two places."""
    book = shed.mirror.view()
    total = 0
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        total += book[card.shade].minutes
    return round(total / 60.0, 2)


def bath_spread(shed, day):
    """Coolest and hottest bath booked on `day`, or None for an empty day."""
    book = shed.mirror.view()
    baths = []
    for card in shed.cards_on(day):
        if card.shade not in book:
            raise UnknownShade(card.shade)
        baths.append(book[card.shade].bath_c)
    if not baths:
        return None
    return (min(baths), max(baths))
