
"""Naive reference: ask for the role's permissions, per role per action."""

import pathlib

SRC = pathlib.Path("authz/audit.py")

ADDITION = '''

def matrix(graph, actions):
    """Which of these actions each role has."""
    out = {}
    for name in graph.names():
        out[name] = sorted(
            action for action in actions if action in permissions_of(graph, name)
        )
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
