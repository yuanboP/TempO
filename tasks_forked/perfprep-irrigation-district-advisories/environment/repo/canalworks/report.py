"""Operator-facing tables."""

from .readings import readings_for, freeboard


def freeboard_table(district):
    """Freeboard at every gate of *district*, in registry order."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    rows = []
    for gate in gates:
        rows.append({"gate": gate.name,
                     "freeboard": freeboard(levels[gate.tag], gate.crest)})
    return rows


def render(rows):
    """Fixed width rendering of a freeboard table."""
    return "\n".join("%-14s %8.3f" % (r["gate"], r["freeboard"]) for r in rows)
