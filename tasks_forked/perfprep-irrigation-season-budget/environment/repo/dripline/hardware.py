"""Physical facts about the valves in the ground."""

DEFAULT_FLOW_LPM = 3.0

FLOW_LPM = {
    "north-lawn": 6.5,
    "south-lawn": 6.0,
    "hedge-row": 2.25,
    "orchard": 9.0,
    "raised-beds": 1.75,
    "greenhouse": 1.25,
}

MAX_CONCURRENT_VALVES = 2


def flow_lpm(zone_id: str) -> float:
    """Litres per minute delivered while *zone_id* is open."""
    return FLOW_LPM.get(zone_id, DEFAULT_FLOW_LPM)


def register_flow(zone_id: str, lpm: float) -> None:
    if lpm <= 0:
        raise ValueError("flow must be positive")
    FLOW_LPM[zone_id] = float(lpm)
