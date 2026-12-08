"""Choosing the sling that connects a leg to the point above it."""

from .hardware import DESIGN_FACTOR
from .loads import load_of
from .rig import dead_weight


def rated_load(kg):
    """Apply the design factor to a bare kilogram figure."""
    return kg * DESIGN_FACTOR


def select_sling(node, catalog):
    """Sling that carries *node* from the point above it."""
    return catalog.smallest_rated_for(rated_load(dead_weight(node)))


def sling_for_leg(node, catalog):
    """Sling for a leg quoted on its own, outside a planned rig."""
    return catalog.smallest_rated_for(rated_load(load_of(node)))
