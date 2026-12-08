"""Paperwork that leaves the plant with the metal."""

from .heats import ingot_of


class DocumentDesk:
    """Renders the documents the shipping office prints."""

    def __init__(self, foundry):
        self.foundry = foundry

    def heat_summary(self, heat_id):
        heat = self.foundry.heat(heat_id)
        return [
            "HEAT %s %s" % (heat.heat_id, heat.alloy),
            "INGOTS %d" % len(heat.ingots),
            "STAMP %s" % self.foundry.stamp(heat),
        ]

    def dispatch_note(self, shipment):
        lines = ["DISPATCH %s TO %s" % (shipment.ref, shipment.consignee)]
        for heat_id in shipment.heat_ids():
            heat = self.foundry.heat(heat_id)
            lines.append(
                "  %s %s stamp %s" % (heat.heat_id, heat.alloy, self.foundry.stamp(heat))
            )
        lines.append("TOTAL %.3f KG" % shipment.total_mass())
        return lines

    def trace_ingot(self, heat_id, ingot_code):
        heat = self.foundry.heat(heat_id)
        ingot = ingot_of(heat, ingot_code)
        return [
            "INGOT %s" % ingot.code,
            "HEAT %s stamp %s" % (heat.heat_id, self.foundry.stamp(heat)),
            "MASS %.3f kg" % ingot.mass_kg,
        ]

    def recall_notice(self, heat_id, reason):
        heat = self.foundry.heat(heat_id)
        return [
            "RECALL %s stamp %s" % (heat.heat_id, self.foundry.stamp(heat)),
            "REASON %s" % reason,
        ]
