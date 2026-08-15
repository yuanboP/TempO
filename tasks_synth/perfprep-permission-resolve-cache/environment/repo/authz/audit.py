
"""Reports over the role graph."""

from .roles import permissions_of


def grants_directly(graph, name):
    """What a role grants without inheritance."""
    return set(graph.role(name).grants)

def orphans(graph):
    """Roles nothing extends."""
    extended = set()
    for name in graph.names():
        extended |= set(graph.role(name).extends)
    return sorted(name for name in graph.names() if name not in extended)


def widest(graph):
    """The role with the most permissions."""
    return max(graph.names(), key=lambda name: len(permissions_of(graph, name)))
