"""Boom-and-tank circuit that sits on a vacuum truck."""

from inletvac.types import CleanRecord, Inlet

GRATE_FACTOR = {
    "curb": 0.85,
    "grate": 1.0,
    "combo": 1.15,
}


def spin_pto(tank_litres):
    """Engage the PTO, pull tank vacuum, and wet the boom seals.

    Returns circuit state consumed by VacuumCircuit.
    """
    target = min(80.0, 18.0 + float(tank_litres) * 0.016)
    level = 0.0
    step = target / 8.0
    for _ in range(8):
        level += step
    return {
        "vacuum_kpa": round(level, 3),
        "tank_litres": float(tank_litres),
        "boom_wet": True,
    }


class VacuumCircuit:
    """Primed tank + boom on one truck."""

    def __init__(self, tank_litres=2500, serial="C-1"):
        self.tank_litres = tank_litres
        self.serial = serial
        self.state = spin_pto(tank_litres)

    def draw(self, inlet: Inlet) -> CleanRecord:
        if inlet.grate_type not in GRATE_FACTOR:
            raise ValueError(f"unknown grate type: {inlet.grate_type!r}")
        factor = GRATE_FACTOR[inlet.grate_type]
        pulled = round(
            inlet.last_debris_kg * factor * (inlet.depth_cm / 120.0),
            3,
        )
        return CleanRecord(
            asset_id=inlet.asset_id,
            debris_kg=pulled,
            vacuum_kpa=self.state["vacuum_kpa"],
        )
