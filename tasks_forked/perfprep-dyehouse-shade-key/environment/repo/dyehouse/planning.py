"""Turn a set of lots into a schedulable run."""

from .calibration import bath_volume
from .loading import bundles_for_recipes

VESSEL_CAPACITY = 420.0
RINSE_FACTOR = 0.35


def _vessel_count(volume):
    count = 1
    while volume / count > VESSEL_CAPACITY:
        count += 1
    return count


def _hold_minutes(bundle, metres):
    span = bundle.peak - bundle.floor
    return int(round(span * 3.0 + metres * 0.02))


def plan_lot(lot, bundle, catalog):
    """Build the plan record for a single lot against an expanded calibration."""
    recipe = catalog.recipe(lot.recipe_id)
    volume = bath_volume(bundle, lot.metres)
    vessels = _vessel_count(volume)

    charges = []
    per_vessel = round(volume / vessels, 3)
    for slot in range(vessels):
        charges.append(
            {
                "vessel": slot + 1,
                "litres": per_vessel,
                "rinse_litres": round(per_vessel * RINSE_FACTOR, 3),
            }
        )

    additives = catalog.additives(lot)
    dosing = {}
    for name in additives:
        dosing[name] = round(volume * (0.004 if name == "caustic" else 0.002), 4)

    hold = _hold_minutes(bundle, lot.metres)
    stages = []
    clock = 0
    for step in recipe.steps:
        stages.append(
            {
                "minutes": step.minutes,
                "temperature": step.temperature,
                "starts_at": clock,
            }
        )
        clock += step.minutes
    stages.append({"minutes": hold, "temperature": 40, "starts_at": clock})
    clock += hold

    record = {
        "lot_id": lot.lot_id,
        "recipe_id": lot.recipe_id,
        "fabric": lot.fabric,
        "metres": lot.metres,
        "tint_offset": lot.tint_offset,
        "litres": volume,
        "vessels": vessels,
        "charges": charges,
        "dosing": dosing,
        "stages": stages,
        "total_minutes": clock,
    }
    return record


def plan_run(catalog, lots):
    """Plan every lot in a run."""
    bundles = bundles_for_recipes([lot.recipe_id for lot in lots], catalog)
    records = []
    for lot in lots:
        records.append(plan_lot(lot, bundles[lot.recipe_id], catalog))
    return records


def run_totals(records):
    return {
        "lots": len(records),
        "litres": round(sum(r["litres"] for r in records), 3),
        "minutes": sum(r["total_minutes"] for r in records),
        "vessels": sum(r["vessels"] for r in records),
    }
