# Bench console for the shop floor.

import json
import sys

from .geometry import panel_from_spec
from .jobs import cut_job_file, run_totals
from .raster import rasterize


def preview(spec):
    # Show one panel on its own bed before it goes into a run.
    panel = panel_from_spec(spec)
    bed = rasterize(panel)
    lines = []
    for row in range(bed.height):
        start = row * bed.width
        chunk = bed.cells[start : start + bed.width]
        lines.append("".join("#" if value else "." for value in chunk))
    return "\n".join(lines)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: stencilworks <job.json> [--preview NAME]")
        return 2
    specs = json.load(open(argv[0]))
    if len(argv) >= 3 and argv[1] == "--preview":
        for spec in specs:
            if spec["name"] == argv[2]:
                print(preview(spec))
                return 0
        print("no such panel: %s" % argv[2])
        return 1
    records = cut_job_file(specs)
    for record in records:
        print("%-16s %6d %8.4f" % (record.name, record.marked, record.ratio))
    totals = run_totals(records)
    print("panels=%(panels)d marked=%(marked)d" % totals)
    return 0
