"""Human-readable form of a pulse plan."""


def render_plan(plan, indent=0):
    """One line per segment, deepest last, two spaces per level."""
    lines = [_render_segment(plan, indent)]
    for child in plan.children:
        lines.extend(render_plan(child, indent + 1))
    return lines


def _render_segment(segment, indent):
    pad = "  " * indent
    tail = "staged x%d" % segment.stages if segment.staged else "single"
    return "%s%s %s %s" % (pad, segment.node.kind, segment.node.key, tail)


def render_text(plan):
    return "\n".join(render_plan(plan))
