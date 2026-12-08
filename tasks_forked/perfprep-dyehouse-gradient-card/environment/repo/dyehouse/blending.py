"""Blending: charging a bath with a recipe and reading the liquor back."""

from . import journal
from .vessels import CHANNELS, VesselRack, make_vessel

RACK = VesselRack(CHANNELS)


def _charge(vessel, recipe, load):
    """Run one strike of `recipe` at `load` into `vessel`."""
    load = float(load)
    for i in range(vessel.channels):
        vessel.slots[i] += recipe.weights[i] * load * vessel.trim[i]
    vessel.strikes += 1
    return vessel


def _draw(vessel):
    """Read the liquor off a charged bath."""
    return tuple(round(s, 9) for s in vessel.slots)


def preview_reading(recipe, load):
    """Read `recipe` at `load` without putting a lot in the journal."""
    return _draw(_charge(make_vessel(CHANNELS), recipe, load))


def blend_lot(recipe, load):
    """Strike one lot and journal it."""
    with RACK.borrow() as vessel:
        _charge(vessel, recipe, load)
        reading = _draw(vessel)
    journal.record(recipe.name, float(load), reading)
    return reading


def restrike_lot(recipe, load, tint):
    """Strike a lot, dump it, and strike it again with the tint pulled in."""
    with RACK.borrow() as vessel:
        _charge(vessel, recipe, load)
        first = _draw(vessel)
        vessel.reset()
        _charge(vessel, recipe.tinted(tint), load)
        second = _draw(vessel)
    journal.record(recipe.name, float(load), first)
    journal.record(recipe.name + "/tint", float(load), second)
    return first, second


def double_strike(recipe, load):
    """Two strikes into the same bath, read once at the end."""
    with RACK.borrow() as vessel:
        _charge(vessel, recipe, load)
        _charge(vessel, recipe, load)
        reading = _draw(vessel)
    journal.record(recipe.name, float(load) * 2.0, reading)
    return reading
