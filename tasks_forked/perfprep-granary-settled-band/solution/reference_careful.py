import io, os, sys

IMPORT_LINE = 'from .envelope import envelope_for, band_of'
HEAD = '"""Weighbridge intake: what the store will take in today."""\n\nfrom dataclasses import dataclass\n\nMAX_MOISTURE = 14.5\nMIN_MASS_KG = 250.0\n\n\n@dataclass\nclass IntakeLine:\n    lot_id: str\n    mass_kg: float\n    accepted: bool\n    note: str\n    band: object = None\n\n\nclass IntakeRun:\n    """One day\'s deliveries settled against a single blend spec."""\n\n    def __init__(self, spec, lots):\n        self.spec = spec\n        self.lots = list(lots)\n\n'
SETTLE = '    def settle(self):\n        envelope = envelope_for(self.spec)\n        lines = []\n        for lot in self.lots:\n            band = band_of(envelope, lot.screen_grade)\n            if lot.moisture > MAX_MOISTURE:\n                lines.append(\n                    IntakeLine(lot.lot_id, lot.mass_kg, False, "damp", band)\n                )\n                continue\n            if lot.mass_kg < MIN_MASS_KG:\n                lines.append(\n                    IntakeLine(lot.lot_id, lot.mass_kg, False, "short", band)\n                )\n                continue\n            lines.append(\n                IntakeLine(lot.lot_id, lot.mass_kg, True, "accepted", band)\n            )\n        return lines\n'
TAIL = '\n    def accepted_mass(self):\n        return sum(line.mass_kg for line in self.settle() if line.accepted)\n\n    def rejected_notes(self):\n        return sorted({line.note for line in self.settle() if not line.accepted})\n'

path = os.path.join("granary", "intake.py")
if not os.path.exists(path):
    sys.exit("run me from the repository root (granary/intake.py not found)")

head = HEAD.replace(
    "from dataclasses import dataclass\n",
    "from dataclasses import dataclass\n\n" + IMPORT_LINE + "\n",
    1,
)

with io.open(path, "w", encoding="utf-8") as fh:
    fh.write(head + SETTLE + TAIL)

print("patched " + path)
