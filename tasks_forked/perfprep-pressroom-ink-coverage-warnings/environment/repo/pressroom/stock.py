"""Paper stocks carried by the shop."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Stock:
    name: str
    caliper_mm: float
    absorbency: float


STOCKS = {
    "gloss-90": Stock("gloss-90", 0.092, 0.31),
    "matte-115": Stock("matte-115", 0.118, 0.44),
    "uncoated-80": Stock("uncoated-80", 0.104, 0.67),
}


def stock(name):
    """Look a stock up by its shop code."""
    return STOCKS[name]
