"""ask hydraulics for the figure at each rendered line"""

import io
import os

SOURCE_0 = '"""Human-readable form of a pulse plan."""\n\nfrom . import hydraulics\n\n\ndef render_plan(plan, indent=0):\n    """One line per segment, deepest last, two spaces per level."""\n    lines = [_render_segment(plan, indent)]\n    for child in plan.children:\n        lines.extend(render_plan(child, indent + 1))\n    return lines\n\n\ndef _render_segment(segment, indent):\n    pad = "  " * indent\n    tail = "staged x%d" % segment.stages if segment.staged else "single"\n    label = "%.1f L/min" % hydraulics.demand_of(segment.node)\n    return "%s%s %s [%s] %s" % (pad, segment.node.kind, segment.node.key, label, tail)\n\n\ndef render_text(plan):\n    return "\\n".join(render_plan(plan))\n'
PATH_0 = 'orchard/render.py'

with io.open(os.path.join(*PATH_0.split("/")), "w") as handle:
    handle.write(SOURCE_0)
print("ask hydraulics for the figure at each rendered line")
