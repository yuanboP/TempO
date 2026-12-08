"""Ponds on a saltern circuit."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Pond:
    name: str
    area_m2: float
    depth_cm: float
    charge_m3: float
    starting_baume: float
    algae: bool
