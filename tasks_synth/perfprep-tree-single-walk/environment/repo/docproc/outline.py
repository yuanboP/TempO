
"""The table of contents."""

from .analyse import Depths, Outline, analyse


def build(tree):
    """Headings and the node census, from one pass."""
    headings, census = analyse(tree, [Outline(), Depths()])
    return {"headings": headings, "census": census}
