"""The estate as it is actually wired, north range downwards."""

from .manifolds import Bed, Manifold, Registry, Zone

MANIFOLDS = (
    Manifold("m-a", "north.head.1", 61, 12),
    Manifold("m-b", "north.head.2", 61, 12),
    Manifold("m-c", "centre.head", 58, 12),
    Manifold("m-d", "south.head", 55, 8),
)

BEDS = (
    Bed("north-range", "North Range", "north"),
    Bed("south-house", "South House", "south"),
    Bed("cold-frame", "Cold Frame", "east"),
)

# Taps that are capped off at the manifold, or beds put to sleep for the season.
DORMANT = frozenset({("m-a", 4), ("m-b", 9), ("m-c", 2)})

_WIRING = (
    ("north-range", "m-a", range(1, 12)),
    ("north-range", "m-b", range(1, 12)),
    ("north-range", "m-c", range(1, 12)),
    ("south-house", "m-c", range(12, 13)),
    ("south-house", "m-d", range(1, 6)),
    ("cold-frame", "m-d", range(6, 9)),
)


def _zones():
    made = []
    counter = 0
    for bed_id, manifold_id, taps in _WIRING:
        for tap in taps:
            counter += 1
            state = "active"
            if (manifold_id, tap) in DORMANT or bed_id == "cold-frame":
                state = "dormant"
            made.append(Zone("z%03d" % counter, bed_id, manifold_id, tap, state))
    # The estate file lists each bed from the far end back towards the door.
    made.reverse()
    return tuple(made)


ZONES = _zones()


def build_registry():
    """The registry the timer board boots with."""
    return Registry(MANIFOLDS, BEDS, ZONES)
