"""Ware placed in a chamber."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ware:
    """A single piece.

    `inversion_c` is the temperature at which this body's silica inverts;
    the packers want to know when each piece passes it.
    """

    ref: str
    shelf: int
    inversion_c: int


def on_shelf(wares, shelf):
    return [ware for ware in wares if ware.shelf == shelf]


def packing_order(wares):
    return sorted(wares, key=lambda ware: (ware.shelf, ware.ref))
