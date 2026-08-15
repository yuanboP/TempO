
"""Careful reference: turn the edges around once for the whole list."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = '''

def blast_radius(graph, names):
    """Every package affected by a change to any of these."""
    from .edges import incoming, walk_back

    names = list(names)
    for name in names:
        graph.get(name)
    if not names:
        return []
    edges = incoming(graph)
    affected = set()
    for name in names:
        affected |= walk_back(edges, name)
    return sorted(affected - set(names))
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
