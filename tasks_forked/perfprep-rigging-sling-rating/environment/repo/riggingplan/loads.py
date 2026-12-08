"""Suspended load at every connection point in a rig.

The load at a point is that point's own dead weight plus everything hanging
below it.
"""

from .rig import children, dead_weight, tag_of


class UnknownLeg(KeyError):
    """Asked for a point that is not part of the rig the table was built for."""


def _sweep(root):
    """Accumulate suspended load bottom-up for every point under *root*."""
    order = []
    stack = [root]
    while stack:
        node = stack.pop()
        order.append(node)
        stack.extend(children(node))

    totals = {}
    for node in reversed(order):
        totals[node] = dead_weight(node) + sum(totals[leg] for leg in children(node))
    return totals


class LoadTable:
    """Suspended load for every point of one rig."""

    def __init__(self, root, totals):
        self.root = root
        self._totals = totals

    def total(self, node):
        try:
            return self._totals[node]
        except KeyError:
            raise UnknownLeg(tag_of(node)) from None

    def __contains__(self, node):
        return node in self._totals

    def __len__(self):
        return len(self._totals)

    def gross(self):
        return self.total(self.root)

    def heaviest(self):
        return max(self._totals, key=self._totals.__getitem__)


def tabulate(root):
    """Load table for the rig rooted at *root*."""
    return LoadTable(root, _sweep(root))


def load_of(node):
    """Suspended load at *node*, including everything below it."""
    return tabulate(node).total(node)
