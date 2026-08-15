
"""Edges, both ways round."""


def incoming(graph):
    """For each name, the packages that require it directly."""
    edges = {}
    for name in graph.names():
        for required in graph.get(name).requirements():
            edges.setdefault(required, []).append(name)
    return edges


def outgoing(graph):
    """For each name, the packages it requires directly."""
    return {name: list(graph.get(name).requirements()) for name in graph.names()}


def walk_back(edges, start):
    """Everything reachable backwards from a name."""
    seen = set()
    stack = list(edges.get(start, ()))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    return seen
