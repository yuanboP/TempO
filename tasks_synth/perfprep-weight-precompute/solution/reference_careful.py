
"""Careful reference: build the table once, resolve every draw against it."""

import pathlib

SRC = pathlib.Path("balancer/plan.py")

ADDITION = '''

def simulate(backends, draws):
    """How many draws land on each backend."""
    from .weights import cumulative, resolve

    counts = {backend.name: 0 for backend in backends}
    if not counts:
        return counts
    table = cumulative(backends)
    for draw in draws:
        landed = resolve(table, draw)
        if landed is not None:
            counts[landed] += 1
    return counts
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
