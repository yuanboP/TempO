"""Heats poured on the melt deck and the ingots cut from them."""

from dataclasses import dataclass


class UnknownHeat(LookupError):
    """Raised when a heat number cannot be resolved."""


class UnknownIngot(LookupError):
    """Raised when an ingot code does not belong to the heat."""


@dataclass(frozen=True)
class Ingot:
    code: str
    mass_kg: float
    spectrum: tuple = ()


@dataclass(frozen=True)
class Heat:
    heat_id: str
    alloy: str
    ingots: tuple = ()

    def mass_kg(self):
        return sum(ingot.mass_kg for ingot in self.ingots)


def ingot_of(heat, code):
    """Return the ingot with *code* inside *heat*."""
    for ingot in heat.ingots:
        if ingot.code == code:
            return ingot
    raise UnknownIngot("%s/%s" % (heat.heat_id, code))
