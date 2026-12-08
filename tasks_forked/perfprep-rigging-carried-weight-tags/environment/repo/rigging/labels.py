"""Printed tags that get cable tied to the truss before the rig goes up."""

from .truss import Cluster, Fixture


def render_labels(root):
    """One line per node, indented to match the rig tree."""
    lines = []
    _label(root, 0, lines)
    return lines


def _label(node, depth, lines):
    indent = "  " * depth
    if isinstance(node, Fixture):
        lines.append("%s- %s [%s]" % (indent, node.tag, node.model))
        return
    lines.append("%s%s :: hoist %g kg" % (indent, node.name, node.hoist))
    for child in node.children:
        _label(child, depth + 1, lines)
