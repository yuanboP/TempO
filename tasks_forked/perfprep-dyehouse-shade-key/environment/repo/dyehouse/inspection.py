"""Single-lot lookups for the shop-floor terminal."""

from .calibration import blend_index, shade_key
from .loading import calibration_for


def preview_lot(lot, catalog):
    bundle = calibration_for(lot, catalog)
    return {
        "lot_id": lot.lot_id,
        "code": bundle.code,
        "tint": bundle.tint,
        "blend_index": blend_index(bundle),
        "shade_key": shade_key(bundle),
    }


def describe_recipe(recipe_id, catalog):
    recipe = catalog.recipe(recipe_id)
    return {
        "recipe_id": recipe.recipe_id,
        "code": recipe.code,
        "dwell": recipe.dwell,
        "additives": list(recipe.additives),
    }
