"""Turning a node tree plus bindings into finished text."""

from . import grammar


def paint(node, bindings):
    """Render ``node`` (a Layout or Group) against ``bindings``."""
    pieces = []
    for child in node.children:
        if isinstance(child, grammar.Text):
            pieces.append(child.value)
        elif isinstance(child, grammar.Slot):
            value = bindings.get(child.key)
            if value is None or value == "":
                pieces.append(child.fallback if child.fallback is not None else "")
            else:
                pieces.append(str(value))
        elif child.kind == "when":
            if bindings.get(child.key):
                pieces.append(paint(child, bindings))
        else:
            for row in bindings.get(child.key) or ():
                scope = dict(bindings)
                scope.update(row)
                pieces.append(paint(child, scope))
    return "".join(pieces)


def lines(node, bindings):
    return paint(node, bindings).split("\n")
