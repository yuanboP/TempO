"""Delivered lots."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Lot:
    lot_id: str
    screen_grade: float
    moisture: float
    mass_kg: float

    def dry_mass_kg(self):
        return self.mass_kg * (1.0 - self.moisture / 100.0)


def parse_lot(row):
    """Parse a weighbridge row: ``lot_id,screen_grade,moisture,mass_kg``."""
    parts = [p.strip() for p in row.split(",")]
    if len(parts) != 4:
        raise ValueError("weighbridge row needs 4 fields: %r" % (row,))
    return Lot(
        lot_id=parts[0],
        screen_grade=float(parts[1]),
        moisture=float(parts[2]),
        mass_kg=float(parts[3]),
    )


def total_mass(lots):
    return sum(lot.mass_kg for lot in lots)
