"""A named dyehouse: floor, tickets, and the common yard."""

from .floor import DyeFloor
from .tickets import TicketBook

_common = None


def common_yard():
    global _common
    if _common is None:
        _common = Dyehouse("common")
    return _common


class Dyehouse:
    def __init__(self, sign="east-yard"):
        self.sign = sign
        self.floor = DyeFloor(sign)
        self.book = TicketBook()

    def immerse(self, bolt, liquor, minutes):
        dyed = self.floor.immerse(bolt, liquor, minutes)
        self.book.record("immerse", dyed)
        return dyed

    def overdye(self, bolt, liquor, minutes):
        dyed = self.floor.overdye(bolt, liquor, minutes)
        self.book.record("overdye", dyed)
        return dyed

    def sample(self, liquor, fibre):
        card = self.floor.sample(liquor, fibre)
        self.book.record("sample", card)
        return card
