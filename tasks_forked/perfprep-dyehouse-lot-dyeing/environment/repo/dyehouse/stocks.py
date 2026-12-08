"""The stock room: what the dyehouse keeps on the shelf."""

from .errors import UnknownShade

#: shade -> (potency, grind passes needed to fully dissolve the stock)
STOCK = {
    "indigo": (0.72, 18),
    "madder": (0.55, 12),
    "weld": (0.41, 9),
    "cochineal": (0.86, 21),
    "walnut": (0.33, 7),
    "logwood": (0.64, 15),
    "osage": (0.49, 11),
}

#: how greedily a fibre takes up liquor
FIBRE_AFFINITY = {
    "merino": 1.0,
    "silk": 1.35,
    "cotton": 0.62,
    "linen": 0.48,
    "alpaca": 0.91,
    "mohair": 1.08,
}

#: mordant -> multiplier on the finished liquor
MORDANT_PULL = {
    "alum": 1.0,
    "iron": 0.83,
    "tin": 1.12,
    "none": 0.7,
}

#: pairings the dyehouse refuses outright
INCOMPATIBLE = {
    ("iron", "silk"),
    ("tin", "linen"),
}


def potency(shade):
    try:
        return STOCK[shade][0]
    except KeyError:
        raise UnknownShade(shade) from None


def grind_passes(shade):
    try:
        return STOCK[shade][1]
    except KeyError:
        raise UnknownShade(shade) from None


def known_shades():
    return sorted(STOCK)
