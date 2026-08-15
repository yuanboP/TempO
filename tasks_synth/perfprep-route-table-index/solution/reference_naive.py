
"""Naive reference: every pair, through the overlap check that already exists."""

import pathlib

SRC = pathlib.Path("router/lint.py")

ADDITION = '''

def conflicts(router):
    """Every pair of routes that could both match some path."""
    found = []
    routes = router.routes
    for i, first in enumerate(routes):
        for second in routes[i + 1:]:
            if patterns_overlap(first, second):
                found.append((first.name, second.name))
    return sorted(set(found))
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
