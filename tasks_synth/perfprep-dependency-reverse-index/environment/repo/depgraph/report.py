
"""Reports built on the graph."""


def depth_of(graph, name):
    """How many levels of requirement sit under this package."""
    graph.get(name)
    requires = graph.get(name).requirements()
    if not requires:
        return 0
    return 1 + max(depth_of(graph, r) if r in graph.packages else 0 for r in requires)


def leaves(graph):
    """Packages that require nothing."""
    return sorted(n for n in graph.names() if not graph.get(n).requirements())


def uses(graph, name, other):
    """Whether one package requires another, directly or transitively."""
    return other in graph.dependencies_of(name)
