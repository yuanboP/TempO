"""Reference implementation: carried weight on cluster tags."""

SOURCE = '''"""Printed tags that get cable tied to the truss before the rig goes up."""

from .loads import LoadIndex
from .truss import Cluster, Fixture


def render_labels(root):
    """One line per node, indented to match the rig tree."""
    lines = []
    index = LoadIndex.build(root)
    _label(root, 0, lines, index)
    return lines


def _label(node, depth, lines, index):
    indent = "  " * depth
    if isinstance(node, Fixture):
        lines.append("%s- %s [%s]" % (indent, node.tag, node.model))
        return
    carrying = index.load_of(node)
    lines.append(
        "%s%s :: hoist %g kg :: carrying %.1f kg" % (indent, node.name, node.hoist, carrying)
    )
    for child in node.children:
        _label(child, depth + 1, lines, index)
'''

with open("rigging/labels.py", "w") as handle:
    handle.write(SOURCE)
print("patched rigging/labels.py")
