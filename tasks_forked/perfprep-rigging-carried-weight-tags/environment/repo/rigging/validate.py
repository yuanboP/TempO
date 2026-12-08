"""Spot checks the rigger runs against one branch at a time."""

from .loads import subtree_load
from .truss import Cluster


def branch_weight(node):
    """What this one branch weighs, taken on its own."""
    return subtree_load(node)


def fits_on(node, hoist_rating):
    """Whether this one branch may fly from a hoist of the given rating."""
    return subtree_load(node) <= hoist_rating


def find_cluster(root, name):
    """The first cluster with this name, or None."""
    if isinstance(root, Cluster):
        if root.name == name:
            return root
        for child in root.children:
            found = find_cluster(child, name)
            if found is not None:
                return found
    return None
