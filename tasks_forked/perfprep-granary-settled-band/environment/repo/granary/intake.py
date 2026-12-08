"""Weighbridge intake: what the store will take in today."""

from dataclasses import dataclass

MAX_MOISTURE = 14.5
MIN_MASS_KG = 250.0


@dataclass
class IntakeLine:
    lot_id: str
    mass_kg: float
    accepted: bool
    note: str


class IntakeRun:
    """One day's deliveries settled against a single blend spec."""

    def __init__(self, spec, lots):
        self.spec = spec
        self.lots = list(lots)

    def settle(self):
        lines = []
        for lot in self.lots:
            if lot.moisture > MAX_MOISTURE:
                lines.append(IntakeLine(lot.lot_id, lot.mass_kg, False, "damp"))
                continue
            if lot.mass_kg < MIN_MASS_KG:
                lines.append(IntakeLine(lot.lot_id, lot.mass_kg, False, "short"))
                continue
            lines.append(IntakeLine(lot.lot_id, lot.mass_kg, True, "accepted"))
        return lines

    def accepted_mass(self):
        return sum(line.mass_kg for line in self.settle() if line.accepted)

    def rejected_notes(self):
        return sorted({line.note for line in self.settle() if not line.accepted})
