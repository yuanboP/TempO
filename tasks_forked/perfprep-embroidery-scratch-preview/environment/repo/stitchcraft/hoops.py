"""Hoop sizes the machine can mount, in millimetres."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Hoop:
    name: str
    width: int
    height: int


HOOPS = {
    hoop.name: hoop
    for hoop in (
        Hoop("small", 100, 100),
        Hoop("midi", 130, 180),
        Hoop("mega", 200, 300),
    )
}

DEFAULT_HOOP = HOOPS["midi"]
