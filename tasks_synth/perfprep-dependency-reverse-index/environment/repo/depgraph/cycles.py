
"""Cycle detection."""


def incoming(graph):
    """For each name, the packages that require it directly."""
    edges = {}
    for name in graph.names():
        for required in graph.get(name).requirements():
            edges.setdefault(required, []).append(name)
    return edges


def in_a_cycle(graph, name):
    """Whether a package takes part in a requirement cycle."""
    graph.get(name)
    edges = incoming(graph)
    seen = set()
    stack = list(edges.get(name, ()))
    while stack:
        current = stack.pop()
        if current == name:
            return True
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    return False


def cyclic(graph):
    """Every package that takes part in a cycle, sorted."""
    edges = incoming(graph)
    found = []
    for name in graph.names():
        seen = set()
        stack = list(edges.get(name, ()))
        while stack:
            current = stack.pop()
            if current == name:
                found.append(name)
                break
            if current in seen:
                continue
            seen.add(current)
            stack.extend(edges.get(current, ()))
    return sorted(found)
