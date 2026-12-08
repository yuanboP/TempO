"""What the night costs."""

from .rules import berth_length, needs_high_cleat

METRE_RATE = 1.75
HULL_RATE = {"mono": 1.0, "multi": 1.35, "motor": 1.2}
CLEAT_SURCHARGE = 4.50


def nightly_charges(vessels, register):
    """Charge per vessel name for one night alongside."""
    charges = {}
    for vessel in vessels:
        profile = register.profile(vessel.class_code)
        cost = berth_length(profile, vessel) * METRE_RATE * HULL_RATE[profile.hull]
        if needs_high_cleat(profile):
            cost += CLEAT_SURCHARGE
        charges[vessel.name] = round(cost, 2)
    return charges


def takings(vessels, register):
    """Everything the harbour office bills tonight."""
    return round(sum(nightly_charges(vessels, register).values()), 2)
