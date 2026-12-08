"""Chambers in the kiln room and the atmosphere each one holds."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Kiln:
    """One chamber on the floor."""

    kiln_id: str
    chamber_litres: int
    element_kw: float
    insulation_r: int
    fuel: str
    vent_cfm: int


@dataclass(frozen=True)
class Atmosphere:
    """What the chamber breathes while it climbs."""

    kiln_id: str
    reduction: bool
    exchange_per_hour: float


def atmosphere_for(kiln):
    """Derive the working atmosphere of a chamber from its venting."""
    exchange = round(kiln.vent_cfm * 60.0 / max(kiln.chamber_litres, 1) / 35.3, 3)
    return Atmosphere(kiln.kiln_id, kiln.fuel != "electric", exchange)


def chamber_depth_cm(kiln):
    """Rough interior depth, used when stacking shelves."""
    return round((kiln.chamber_litres * 1000.0) ** (1.0 / 3.0), 1)
