"""Paperwork for the venue."""

from .loads import LoadIndex, heaviest
from .truss import Cluster, clusters, fixtures


def summary(root):
    """One dictionary the production manager signs off."""
    index = LoadIndex.build(root)
    tops = [c for c in root.children if isinstance(c, Cluster)]
    worst = heaviest(tops, index) if tops else None
    return {
        "rig": root.name,
        "total": index.load_of(root),
        "hoists": sum(1 for _ in clusters(root)),
        "lamps": sum(1 for _ in fixtures(root)),
        "heaviest_leg": worst.name if worst is not None else None,
    }


def by_leg(root):
    """Carried load of every top level leg, keyed by name."""
    index = LoadIndex.build(root)
    legs = {}
    for child in root.children:
        if isinstance(child, Cluster):
            legs[child.name] = index.load_of(child)
    return legs
