"""Readable summaries of a compiled draft."""

from .blocks import paths


def section_lines(root, spans):
    """One line per block group sitting directly under the root."""
    lines = []
    for child in root.children:
        lines.append("%-18s %8d" % (child.name, spans.of(child)))
    return tuple(lines)


def heaviest_sections(root, spans, limit=3):
    """Dotted paths of the widest non-leaf blocks, widest first."""
    ranked = sorted(
        ((spans.of(block), path) for path, block in paths(root) if not block.is_leaf),
        key=lambda pair: (-pair[0], pair[1]),
    )
    return tuple(path for _, path in ranked[:limit])
