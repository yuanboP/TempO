# Cutting runs.

from .beds import SHOP_POOL
from .geometry import panel_from_spec, sort_key
from .raster import coverage_of, rasterize_onto, stroke_checksum


class CutRecord(object):
    __slots__ = ("name", "marked", "ratio", "checksum")

    def __init__(self, name, marked, ratio, checksum):
        self.name = name
        self.marked = marked
        self.ratio = ratio
        self.checksum = checksum

    def as_dict(self):
        return {
            "name": self.name,
            "marked": self.marked,
            "ratio": self.ratio,
            "checksum": self.checksum,
        }


def cut_panel(panel):
    with SHOP_POOL.borrow(panel.width, panel.height) as bed:
        marked = rasterize_onto(panel, bed)
        return CutRecord(
            panel.name, marked, coverage_of(marked, panel), stroke_checksum(bed)
        )


def cut_run(panels):
    ordered = sorted(panels, key=sort_key)
    return [cut_panel(panel) for panel in ordered]


def cut_job_file(specs):
    return cut_run([panel_from_spec(spec) for spec in specs])


def run_totals(records):
    return {
        "panels": len(records),
        "marked": sum(record.marked for record in records),
    }
