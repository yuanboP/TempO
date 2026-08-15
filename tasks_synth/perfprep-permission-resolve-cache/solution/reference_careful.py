
"""Careful reference: the graph remembers a role's permission set."""

import pathlib

SRC = pathlib.Path("authz/audit.py")

ADDITION = '''

def matrix(graph, actions):
    """Which of these actions each role has."""
    wanted = list(actions)
    out = {}
    for name in graph.names():
        held = graph.resolve(name)
        out[name] = sorted(action for action in wanted if action in held)
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
