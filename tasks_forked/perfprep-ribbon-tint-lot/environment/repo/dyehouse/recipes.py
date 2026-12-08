"""Liquor recipes kept on the yard book."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Liquor:
    dyestuff: str
    mordant: str
    parts_water: int
    temp_c: int

    def key(self):
        return (self.dyestuff, self.mordant, self.parts_water, self.temp_c)

    def label(self):
        return "%s/%s@%s" % (self.dyestuff, self.mordant, self.temp_c)


INDIGO = Liquor("indigo", "none", 20, 25)
MADDER = Liquor("madder", "alum", 15, 80)
WELD = Liquor("weld", "alum", 12, 70)
COCHINEAL = Liquor("cochineal", "tin", 18, 75)
LOGWOOD = Liquor("logwood", "iron", 14, 90)


STOCK = {
    "indigo": INDIGO,
    "madder": MADDER,
    "weld": WELD,
    "cochineal": COCHINEAL,
    "logwood": LOGWOOD,
}


def named(dyestuff):
    try:
        return STOCK[dyestuff]
    except KeyError:
        raise KeyError("no stock liquor for %r" % (dyestuff,))
