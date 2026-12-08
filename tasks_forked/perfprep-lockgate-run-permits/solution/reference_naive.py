
"""Naive reference: over the resolve() this module already provides."""

import pathlib

SRC = pathlib.Path("lockgate/inspect.py")

ADDITION = '''

def run_permits(steps, requests):
    """Which step, if any, turns each request away."""
    steps = list(steps)
    for step in steps:
        resolve(step)
    out = []
    for request in requests:
        refused = None
        for step in steps:
            check = resolve(step)
            if not check.run(request):
                refused = check.name
                break
        out.append(refused)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
