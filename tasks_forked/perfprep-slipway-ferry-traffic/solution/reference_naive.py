
"""Naive reference: over the replay() this module already provides."""

import pathlib

SRC = pathlib.Path("slipway/audit.py")

ADDITION = '''

def foot_passengers(terminal):
    """The passenger-service traffic figures."""
    out = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
    for kind in ("ferry", "foot-ferry"):
        for movement in replay(terminal, kind):
            if movement.direction == "in":
                out["arrivals"] += 1
                out["arrived"] += movement.passengers
            else:
                out["departures"] += 1
                out["departed"] += movement.passengers
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
