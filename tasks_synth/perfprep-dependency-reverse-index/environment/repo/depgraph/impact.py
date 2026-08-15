
"""What a change reaches."""

from .edges import incoming, walk_back


def impacted_by(graph, name):
    """Every package affected by a change to this one, sorted."""
    graph.get(name)
    affected = walk_back(incoming(graph), name)
    affected.discard(name)
    return sorted(affected)


def impacts(graph, name, other):
    """Whether a change to one package reaches another."""
    return other in impacted_by(graph, name)
