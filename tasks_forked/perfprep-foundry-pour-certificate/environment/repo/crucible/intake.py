"""Weighbridge intake, run before a heat reaches the melt shop register."""

from . import assay, marks
from .heats import ingot_of


def receiving_slip(heat):
    return [
        "RECEIVED %s %s" % (heat.heat_id, heat.alloy),
        "STAMP %s" % assay.short_stamp(heat),
        "MASS %.3f KG" % heat.mass_kg(),
    ]


def gate_tag(heat, ingot_code):
    """Tag tied to one ingot as it comes off the truck."""
    return marks.ingot_mark(heat, ingot_of(heat, ingot_code))
