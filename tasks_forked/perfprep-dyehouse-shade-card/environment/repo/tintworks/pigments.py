"""Pigment strengths, as measured by the bench in the back room.

Strengths are whole numbers so the floor can do the arithmetic by hand
when the terminal is down.
"""

STRENGTH = {
    "azurite": 7,
    "madder": 11,
    "weld": 5,
    "logwood": 13,
    "cochineal": 17,
    "indigo": 19,
    "ochre": 3,
    "gall": 23,
    "saffron": 29,
}


def strength(pigment):
    """Strength of `pigment`."""
    try:
        return STRENGTH[pigment]
    except KeyError:
        raise KeyError("unknown pigment: %r" % (pigment,))


def known():
    """Every pigment the house stocks, in shelf order."""
    return sorted(STRENGTH)
