"""Bench inspection of a single card."""

from . import blending, vats


def spot_check(recipe, capacity=vats.DEFAULT_CAPACITY):
    """Read the shade of one card at the inspection bench."""
    return round(blending.sample_shade(recipe, capacity), 6)


def certificate(recipe, capacity=vats.DEFAULT_CAPACITY):
    shade = spot_check(recipe, capacity)
    return "%s  %s  %.6f" % (recipe.code, recipe.dominant(), shade)
