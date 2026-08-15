
"""Cycle detection."""

from .edges import incoming, walk_back


def in_a_cycle(graph, name):
    """Whether a package takes part in a requirement cycle."""
    graph.get(name)
    return name in walk_back(incoming(graph), name)


def cyclic(graph):
    """Every package that takes part in a cycle, sorted."""
    edges = incoming(graph)
    return sorted(name for name in graph.names() if name in walk_back(edges, name))
