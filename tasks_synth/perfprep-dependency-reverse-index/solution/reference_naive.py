
"""Naive reference: the plural of the function that already exists."""

import pathlib

SRC = pathlib.Path("depgraph/report.py")

ADDITION = '''

def blast_radius(graph, names):
    """Every package affected by a change to any of these."""
    names = list(names)
    affected = set()
    for name in names:
        affected |= set(impacted_by(graph, name))
    return sorted(affected - set(names))
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
