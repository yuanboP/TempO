"""Overtopping alarms."""

from .readings import readings_for, freeboard

MARGIN = 1.0


def overtopping_alarms(district):
    """Gates of *district* whose freeboard has fallen below the margin."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    hits = []
    for gate in gates:
        head = freeboard(levels[gate.tag], gate.crest)
        if head < MARGIN:
            hits.append({"gate": gate.name, "freeboard": head})
    return hits
