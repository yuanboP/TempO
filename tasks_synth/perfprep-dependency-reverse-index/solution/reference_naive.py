
"""Naive reference: ask every package whether it uses the changed one."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = '''

def impacted_by(graph, name):
    """Every package affected by a change to this one."""
    graph.get(name)
    return sorted(
        other for other in graph.names() if other != name and uses(graph, other, name)
    )
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
