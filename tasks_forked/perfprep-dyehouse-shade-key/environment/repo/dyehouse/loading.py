"""Helpers that turn catalog entries into calibration bundles."""

from . import calibration


def calibration_for(lot, catalog):
    return calibration.retint(calibration.build_bundle(catalog.recipe(lot.recipe_id)), lot.tint_offset)


def bundles_for_recipes(recipe_ids, catalog):
    wanted = sorted(set(recipe_ids))
    return {rid: calibration.build_bundle(catalog.recipe(rid)) for rid in wanted}
