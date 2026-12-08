"""Shared fixtures for the dyehouse tests."""

from dyehouse.archive import Recipe
from dyehouse.cards import LotCard


def recipe(shade, bath_c, minutes, dyes=(("indigo", 1.0),)):
    return Recipe(shade=shade, bath_c=bath_c, minutes=minutes, dyes=dyes)


RECIPES = [
    recipe("VT-10", 60, 30, (("indigo", 1.5), ("salt", 20.0))),
    recipe("VT-20", 85, 45, (("madder", 2.0),)),
    recipe("VT-30", 72, 25, (("indigo", 0.5), ("madder", 0.5))),
    recipe("VT-40", 104, 55, (("weld", 3.0),)),
]

CARDS = [
    LotCard("L1", "VT-20", 12.0, "mon"),
    LotCard("L2", "VT-10", 8.0, "mon"),
    LotCard("L3", "VT-30", 4.0, "tue"),
]
