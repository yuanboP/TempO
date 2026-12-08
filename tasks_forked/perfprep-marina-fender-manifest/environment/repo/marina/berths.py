"""Handing out berths for the night."""

from .rules import berth_length

BERTHS = [
    ("A1", 14.0),
    ("A2", 14.0),
    ("A3", 18.0),
    ("B1", 22.0),
    ("B2", 22.0),
    ("B3", 28.0),
    ("C1", 34.0),
    ("C2", 40.0),
    ("C3", 46.0),
    ("D1", 56.0),
    ("D2", 68.0),
]


def assign_berths(vessels, register):
    """Give every vessel the shortest berth it fits in."""
    free = sorted(BERTHS, key=lambda berth: berth[1])
    given = {}
    for vessel in sorted(vessels, key=lambda v: -v.length_m):
        profile = register.profile(vessel.class_code)
        needed = berth_length(profile, vessel)
        given[vessel.name] = None
        for index, (berth_id, length) in enumerate(free):
            if length >= needed:
                free.pop(index)
                given[vessel.name] = berth_id
                break
    return given


def spare_berths(vessels, register):
    """Berth ids nobody was given."""
    taken = {b for b in assign_berths(vessels, register).values() if b}
    return [berth_id for berth_id, _ in BERTHS if berth_id not in taken]
