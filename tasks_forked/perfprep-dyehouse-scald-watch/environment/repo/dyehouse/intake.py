"""Vetting a lot card at the counter, one card at a time."""

from .lookup import bath_c_for

BOIL_C = 98


class CardRejected(ValueError):
    """Raised when a lot card cannot be taken onto the books."""


def vet_card(shed, card):
    """Check one card at the counter and hand back its bath temperature."""
    if card.kilos <= 0:
        raise CardRejected("kilos must be positive: " + card.lot)
    if not card.day:
        raise CardRejected("no day booked: " + card.lot)
    bath_c = bath_c_for(shed, card.shade)
    if bath_c > BOIL_C:
        raise CardRejected("%s boils at %dC" % (card.shade, bath_c))
    return bath_c
