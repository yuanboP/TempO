"""Sample casks used by the warehouse tests and the clerk's sandbox."""

from excise.casks import Cask
from excise.vault import seal_bond

SPIRITS = ("malt", "grain", "rum", "brandy", "geneva")
BRANDS = ("HAY", "KERR", "PITT", "VOSS", "DUNN")
PAINTS = ("red", "blue", "black", "green")


def make_cask(index, prefix="K"):
    spirit = SPIRITS[index % len(SPIRITS)]
    brand = BRANDS[index % len(BRANDS)]
    paint = PAINTS[index % len(PAINTS)]
    return Cask(
        mark="%s-%04d" % (prefix, index + 1),
        spirit=spirit,
        strength=80 + (index % 21),
        litres=180.0 + (index % 40) * 0.5,
        floor=1 + (index // 8) % 4,
        stack="%c%d" % (65 + (index % 8), 1 + (index % 5)),
        stave_brand=brand,
        head_paint=paint,
        bung_seal="WX-%s-%02d" % (brand, index % 17),
    )


def make_casks(count, prefix="K"):
    return [make_cask(i, prefix=prefix) for i in range(count)]


def sample_bond():
    return seal_bond("V-3", "2026-Q1", make_casks(6), officer="M. Hale")
