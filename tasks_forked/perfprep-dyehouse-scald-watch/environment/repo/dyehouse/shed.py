"""The dye shed itself: archive, mirror and the book of lot cards."""

from .archive import SwatchArchive
from .mirror import RecipeMirror


class DyeShed:
    """Everything the floor needs to plan a week."""

    def __init__(self, archive, cards=()):
        self.archive = archive
        self.mirror = RecipeMirror(archive)
        self._cards = list(cards)

    def cards_on(self, day):
        """Lot cards booked on `day`, in the order they were taken."""
        return [c for c in self._cards if c.day == day]

    def all_cards(self):
        """Every lot card on the books."""
        return list(self._cards)

    def card(self, lot):
        """The lot card with this lot id."""
        for c in self._cards:
            if c.lot == lot:
                return c
        raise KeyError(lot)

    def days(self):
        """Days that have at least one card booked, sorted."""
        return sorted({c.day for c in self._cards})

    def accept(self, card):
        """Vet a card at the counter and put it on the books."""
        from .intake import vet_card

        vet_card(self, card)
        self._cards.append(card)
        return card


def open_shed(recipes, cards=()):
    """Open a shed against these recipes and cards, mirror ready."""
    shed = DyeShed(SwatchArchive(recipes), cards)
    shed.mirror.refresh()
    return shed
