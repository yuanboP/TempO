"""Rack geometry and shelf level bookkeeping."""

from __future__ import annotations

from .appellation import build_index
from .model import slot_of

#: Racks are eight slots tall in this cellar.
RACK_HEIGHT = 8


def shelf_of(bottle):
    """Which shelf level a slot sits on, counting from the floor."""
    return (bottle.position - 1) // RACK_HEIGHT


def occupancy(bottles):
    """Bottles per rack, keyed by rack letter."""
    counts = {}
    for bottle in bottles:
        counts[bottle.rack] = counts.get(bottle.rack, 0) + 1
    return counts


def rack_breakdown(bottles):
    """For each rack, the appellations stored in it and how many of each."""
    index = build_index(bottles)
    out = {}
    for position, bottle in enumerate(bottles):
        label = index.labels[index.codes[position]]
        shelf = out.setdefault(bottle.rack, {})
        shelf[label] = shelf.get(label, 0) + 1
    return out


def duplicate_slots(bottles):
    """Slots claimed by more than one bottle."""
    seen = {}
    for bottle in bottles:
        seen.setdefault(slot_of(bottle), []).append(bottle.tag)
    return {slot: tags for slot, tags in seen.items() if len(tags) > 1}
