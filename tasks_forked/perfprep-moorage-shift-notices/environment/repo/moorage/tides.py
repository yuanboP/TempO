"""Depth checks against the surveyed soundings."""

from .index import occupancy_index
from .model import canonical


def grounding_risk(marina, manifest, clearance_m=0.3):
    """Manifest entries whose hull will not clear the bottom of their slip."""
    held = occupancy_index(marina.berths)
    flagged = []
    for entry in manifest:
        berth = held.get(canonical(entry.registration))
        draft = berth.draft_m if berth is not None else entry.draft_m
        sounding = marina.sounding(entry.slip)
        if sounding is not None and sounding - draft < clearance_m:
            flagged.append((entry.registration, entry.slip))
    return flagged
