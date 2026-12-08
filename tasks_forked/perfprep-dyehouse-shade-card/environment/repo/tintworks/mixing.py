"""Turning a recipe into a reading."""

from . import pigments, vessels


def charge_all(vessel, recipe):
    """Charge every part of `recipe` into `vessel`, then read it."""
    for pigment, grams in recipe.parts:
        vessel.charge(grams * pigments.strength(pigment))
    return vessel.draw()


def mix_sample(recipe, capacity_ml=vessels.DEFAULT_CAPACITY_ML):
    """The reading `recipe` gives at `capacity_ml`."""
    return charge_all(vessels.forge_vessel(capacity_ml), recipe)


def dilute(recipe, litres):
    """`recipe` written out for `litres` of bath."""
    return recipe.scaled(litres)
