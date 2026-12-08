"""Rotation planning for a district."""

from .readings import readings_for


def rotation_plan(district):
    """Ordered rotation slots for *district*, driest headwater first."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    ranked = sorted(gates, key=lambda g: (levels[g.tag] - g.target, g.name))
    return [{"gate": g.name, "slot": i + 1} for i, g in enumerate(ranked)]


def shortfall_hours(district, rate_per_metre=6.0):
    """Hours of supply each gate is short of its target."""
    gates = list(district.gates)
    levels = readings_for([g.tag for g in gates])
    out = {}
    for gate in gates:
        gap = gate.target - levels[gate.tag]
        out[gate.name] = round(max(gap, 0.0) * rate_per_metre, 3)
    return out
