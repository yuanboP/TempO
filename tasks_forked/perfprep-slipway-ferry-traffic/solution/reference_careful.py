
"""Careful reference: the totals were accumulated as the movements were recorded."""

import pathlib

SRC = pathlib.Path("slipway/audit.py")

ADDITION = '''

def foot_passengers(terminal):
    """The passenger-service traffic figures."""
    out = {"arrivals": 0, "arrived": 0, "departures": 0, "departed": 0}
    for kind in ("ferry", "foot-ferry"):
        totals = terminal.totals_for(kind)
        out["arrivals"] += totals["in_sailings"]
        out["arrived"] += totals["in_passengers"]
        out["departures"] += totals["out_sailings"]
        out["departed"] += totals["out_passengers"]
    return out
'''

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\n" + ADDITION)
