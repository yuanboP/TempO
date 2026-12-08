
"""Surveying the whole atlas."""


def scan(atlas):
    """Every region in the atlas, parents before children."""
    stack = [atlas.root]
    while stack:
        here = stack.pop()
        yield here
        stack.extend(reversed(here.children))


def count_regions(atlas):
    """How many regions the atlas holds."""
    return sum(1 for _ in scan(atlas))


def deepest(atlas):
    """The narrowest region in the atlas."""
    best = None
    for region in scan(atlas):
        if best is None or region.width() < best.width():
            best = region
    return best
