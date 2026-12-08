"""Pieces that move through the vats."""

from dataclasses import dataclass


FIBRES = ("wool", "silk", "linen", "cotton")


@dataclass
class Bolt:
    fibre: str
    yards: float
    greige: bool = True


@dataclass(frozen=True)
class DyedBolt:
    fibre: str
    yards: float
    shade: str
    liquor_key: tuple
    minutes: int


@dataclass(frozen=True)
class RibbonLot:
    fibre: str
    metres: float
    shade: str
    liquor_key: tuple


@dataclass(frozen=True)
class Swatch:
    fibre: str
    shade: str
    liquor_key: tuple
