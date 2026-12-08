"""Reagent bookkeeping for a loaded plate."""

DRAW_PER_COUNT = 0.0025
LOW_FRACTION = 0.2


def consumed_uL(counts):
    """Volume drawn off a well for the counts it has accumulated."""
    return round(counts * DRAW_PER_COUNT, 4)


def depletion_state(remaining_uL, nominal_uL):
    """Bucket a remaining volume against the well's nominal charge."""
    if remaining_uL <= 0.0:
        return "empty"
    if remaining_uL < nominal_uL * LOW_FRACTION:
        return "low"
    return "ok"


def reagent_groups(plate):
    """Well ids grouped by the reagent they carry."""
    groups = {}
    for well in plate.wells:
        groups.setdefault(well.reagent, []).append(well.well_id)
    return groups


def nominal_charge(plate, reagent):
    """Total nominal volume of one reagent across the plate."""
    return round(sum(w.nominal_uL for w in plate.wells if w.reagent == reagent), 4)
