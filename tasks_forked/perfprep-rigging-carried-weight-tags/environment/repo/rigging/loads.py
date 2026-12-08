"""Working out what hangs below any point in the rig."""

from . import catalog
from .truss import Cluster, Fixture


def subtree_load(node):
    """Kilograms hanging at and below node."""
    if isinstance(node, Fixture):
        return catalog.rated_load(node)
    return round(sum(subtree_load(child) for child in node.children), 3)


class LoadIndex:
    """Carried load for every node of one rig."""

    def __init__(self, totals):
        self._totals = totals

    def load_of(self, node):
        """Kilograms hanging at and below node."""
        try:
            return self._totals[node]
        except KeyError:
            raise KeyError("node %r is not part of this rig" % (node,))

    def __contains__(self, node):
        return node in self._totals

    def __len__(self):
        return len(self._totals)

    @classmethod
    def build(cls, root):
        totals = {}

        def visit(node):
            if isinstance(node, Fixture):
                total = catalog.rated_load(node)
            else:
                total = round(sum(visit(child) for child in node.children), 3)
            totals[node] = total
            return total

        visit(root)
        return cls(totals)


def heaviest(nodes, index):
    """The node carrying the most, ties going to the first seen."""
    best = None
    for node in nodes:
        if best is None or index.load_of(node) > index.load_of(best):
            best = node
    return best
