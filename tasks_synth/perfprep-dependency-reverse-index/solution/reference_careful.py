
"""Careful reference: turn the edges around once, then walk backwards."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = '''

def impacted_by(graph, name):
    """Every package affected by a change to this one."""
    from .cycles import incoming

    graph.get(name)
    edges = incoming(graph)
    seen = set()
    stack = list(edges.get(name, ()))
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        stack.extend(edges.get(current, ()))
    seen.discard(name)
    return sorted(seen)
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
