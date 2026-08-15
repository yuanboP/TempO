
"""Careful reference: the flat table the loader built is already what this asks for."""

import pathlib

SRC = pathlib.Path("confload/query.py")

ADDITION = '''

def under(config, prefix):
    """Every setting under a dotted prefix."""
    if prefix == "":
        return list(config.items())
    head = prefix + "."
    return [(key, value) for key, value in config.items() if key.startswith(head)]
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
