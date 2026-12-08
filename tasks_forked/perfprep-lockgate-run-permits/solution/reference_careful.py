
"""Careful reference: declaring a gate resolves the steps once."""

import pathlib

SRC = pathlib.Path("lockgate/inspect.py")

ADDITION = '''

def run_permits(steps, requests):
    """Which step, if any, turns each request away."""
    from .gate import Denied, Gate

    gate = Gate("permits", steps)
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied as denied:
            out.append(denied.step)
            continue
        out.append(None)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
