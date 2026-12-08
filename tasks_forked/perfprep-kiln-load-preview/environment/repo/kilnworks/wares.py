"""Pieces that go into a chamber, and what each one asks of the firing."""

from dataclasses import dataclass

BODY_MATURITY = {
    "porcelain": 1280,
    "stoneware": 1240,
    "earthenware": 1060,
}

GLAZE_SOAK = {
    "celadon": 20,
    "tenmoku": 30,
    "matte": 15,
    "bare": 0,
}

GLAZE_LIFT = {
    "celadon": 10,
    "tenmoku": 20,
    "matte": 0,
    "bare": -20,
}


@dataclass(frozen=True)
class Ware:
    """A single piece waiting on the shelf."""

    tag: str
    body: str
    glaze: str
    thickness_mm: float
    mass_g: int


def maturity_c(ware):
    """Temperature at which this piece is done."""
    base = BODY_MATURITY[ware.body]
    return base + GLAZE_LIFT[ware.glaze]


def soak_floor(ware):
    """Minutes the piece needs held at peak before the glaze settles."""
    return GLAZE_SOAK[ware.glaze] + int(ware.thickness_mm // 4) * 5


def footprint_cm2(ware):
    """Shelf area the piece occupies."""
    return round(ware.mass_g / 22.0 + ware.thickness_mm * 3.0, 1)
