
"""Careful reference: only routes sharing a head bucket can collide."""

import pathlib

SRC = pathlib.Path("router/lint.py")

ADDITION = '''

def conflicts(router):
    """Every pair of routes that could both match some path."""
    from .router import WILDCARD

    order = {id(route): i for i, route in enumerate(router.routes)}
    wildcards = router.by_head.get(WILDCARD, [])
    found = set()

    def consider(first, second):
        if first is second:
            return
        if not patterns_overlap(first, second):
            return
        a, b = (first, second) if order[id(first)] < order[id(second)] else (second, first)
        found.add((a.name, b.name))

    for head, routes in router.by_head.items():
        for i, first in enumerate(routes):
            for second in routes[i + 1:]:
                consider(first, second)
        if head == WILDCARD:
            continue
        for first in routes:
            for second in wildcards:
                consider(first, second)

    for i, first in enumerate(wildcards):
        for second in wildcards[i + 1:]:
            consider(first, second)

    return sorted(found)
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
