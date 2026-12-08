"""Shipments: ingots picked off the floor for one consignee."""

from dataclasses import dataclass


@dataclass(frozen=True)
class ShipmentLine:
    heat_id: str
    ingot_code: str
    mass_kg: float


@dataclass(frozen=True)
class Shipment:
    ref: str
    consignee: str
    lines: tuple = ()

    def total_mass(self):
        return sum(line.mass_kg for line in self.lines)

    def heat_ids(self):
        return sorted({line.heat_id for line in self.lines})
