METHOD = '''
    def pour_certificate(self, shipment):
        lines = [
            "POUR CERTIFICATE %s" % shipment.ref,
            "CONSIGNEE %s" % shipment.consignee,
        ]
        total = 0.0
        for entry in shipment.lines:
            heat = self.foundry.heat(entry.heat_id)
            ingot = ingot_of(heat, entry.ingot_code)
            mark = marks.compose_mark(self.foundry.stamp(heat), ingot.code)
            lines.append("  %s  %.3f kg" % (mark, entry.mass_kg))
            total += entry.mass_kg
        lines.append("TOTAL %d INGOTS %.3f KG" % (len(shipment.lines), total))
        return lines
'''

import io
import os

PATH = os.path.join("crucible", "documents.py")
ANCHOR = "from .heats import ingot_of"
IMPORTS = "from . import marks\nfrom .heats import ingot_of"

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

assert "pour_certificate" not in source, "already applied"
assert ANCHOR in source, "import anchor missing"
if "from . import marks" not in source:
    source = source.replace(ANCHOR, IMPORTS, 1)

source = source.rstrip("\n") + "\n" + METHOD

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source)

print("applied %s" % PATH)
