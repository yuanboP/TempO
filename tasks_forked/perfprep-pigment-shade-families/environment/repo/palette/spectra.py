"""Reflectance tables and illuminant compilation."""

BANDS = 8

PIGMENTS = {
    "bone": (88, 90, 91, 92, 92, 91, 90, 88),
    "ochre": (18, 26, 44, 68, 82, 86, 84, 79),
    "madder": (22, 20, 19, 24, 41, 70, 88, 90),
    "verditer": (34, 58, 82, 88, 71, 40, 26, 21),
    "smalt": (72, 84, 66, 38, 24, 19, 18, 20),
    "umber": (20, 24, 29, 34, 38, 40, 41, 39),
    "orpiment": (16, 22, 40, 74, 90, 92, 90, 86),
    "lampblack": (7, 7, 8, 8, 9, 9, 9, 8),
    "vermilion": (19, 18, 20, 30, 58, 84, 90, 88),
    "malachite": (30, 52, 79, 84, 62, 33, 24, 22),
}

ILLUMINANTS = {
    "north-window": (54, 62, 71, 78, 80, 76, 68, 59),
    "tungsten": (18, 24, 33, 46, 62, 79, 92, 99),
    "overcast": (61, 70, 77, 81, 80, 74, 65, 55),
    "candle": (11, 15, 22, 34, 52, 74, 95, 104),
}


def compile_lightbank(illuminant):
    """Fold an illuminant emission curve into normalised per-band weights.

    Neighbouring bands bleed into one another, so every band is resolved against
    the whole curve rather than against its own reading alone.
    """
    curve = ILLUMINANTS[illuminant]
    bank = []
    for i, emitted in enumerate(curve):
        spread = 0.0
        for j, neighbour in enumerate(curve):
            spread += neighbour / (1.0 + abs(i - j) ** 1.5)
        bank.append(emitted * spread)
    total = sum(bank) or 1.0
    return tuple(weight / total for weight in bank)
