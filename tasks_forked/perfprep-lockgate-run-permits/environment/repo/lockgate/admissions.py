
"""The admissions path."""

from .gate import Denied


def admit_all(gate, requests):
    """Run one declared gate over a queue of requests."""
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied:
            continue
        out.append(request)
    return out


def turned_away(gate, requests):
    """Which step turned each refused request away, in order."""
    out = []
    for request in requests:
        try:
            gate.admit(request)
        except Denied as denied:
            out.append((request["id"], denied.step))
    return out
