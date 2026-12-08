"""carry the draw on the segment the plan already built"""

import io
import os

SOURCE_0 = '"""Turn a manifold into a pulse plan."""\n\nfrom dataclasses import dataclass, field\n\nfrom . import hydraulics\nfrom . import staging\n\n\n@dataclass\nclass Segment:\n    """A tapping point together with the pulse count it was given."""\n\n    node: object\n    stages: int\n    draw: float = 0.0\n    children: list = field(default_factory=list)\n\n    @property\n    def staged(self):\n        return self.stages > 1\n\n\ndef build_plan(root, capacity):\n    draws = hydraulics.survey(root)\n    return _segment(root, draws, capacity)\n\n\ndef _segment(node, draws, capacity):\n    return Segment(\n        node=node,\n        stages=staging.stages_for(node, draws, capacity),\n        draw=draws[node.key],\n        children=[_segment(child, draws, capacity) for child in node.children],\n    )\n\n\ndef segments(plan):\n    yield plan\n    for child in plan.children:\n        for segment in segments(child):\n            yield segment\n\n\ndef staged_keys(plan):\n    return [segment.node.key for segment in segments(plan) if segment.staged]\n\n\ndef pulse_total(plan):\n    return sum(segment.stages for segment in segments(plan))\n'
PATH_0 = 'orchard/plan.py'
SOURCE_1 = '"""Human-readable form of a pulse plan."""\n\n\ndef render_plan(plan, indent=0):\n    """One line per segment, deepest last, two spaces per level."""\n    lines = [_render_segment(plan, indent)]\n    for child in plan.children:\n        lines.extend(render_plan(child, indent + 1))\n    return lines\n\n\ndef _render_segment(segment, indent):\n    pad = "  " * indent\n    tail = "staged x%d" % segment.stages if segment.staged else "single"\n    label = "%.1f L/min" % segment.draw\n    return "%s%s %s [%s] %s" % (pad, segment.node.kind, segment.node.key, label, tail)\n\n\ndef render_text(plan):\n    return "\\n".join(render_plan(plan))\n'
PATH_1 = 'orchard/render.py'

with io.open(os.path.join(*PATH_0.split("/")), "w") as handle:
    handle.write(SOURCE_0)
with io.open(os.path.join(*PATH_1.split("/")), "w") as handle:
    handle.write(SOURCE_1)
print("carry the draw on the segment the plan already built")
