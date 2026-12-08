"""Turning a block tree into the picks a loom actually runs."""

from .blocks import paths


class Pick:
    """One shed of the loom: where it comes from, how wide, which shafts."""

    __slots__ = ("path", "span", "shafts")

    def __init__(self, path, span, shafts):
        self.path = path
        self.span = span
        self.shafts = tuple(shafts)

    def __repr__(self):
        return "Pick(%r, %d, %r)" % (self.path, self.span, self.shafts)


def plan_picks(root, spans):
    """One pick per leaf block, in draft order."""
    picks = []
    for path, block in paths(root):
        if block.is_leaf:
            picks.append(Pick(path, spans.of(block), block.shafts))
    return tuple(picks)


def shaft_load(root, spans):
    """Threads assigned to each shaft across the whole draft."""
    load = {}
    for _, block in paths(root):
        if not block.is_leaf or not block.shafts:
            continue
        share = spans.of(block) // len(block.shafts)
        for shaft in block.shafts:
            load[shaft] = load.get(shaft, 0) + share
    return load
