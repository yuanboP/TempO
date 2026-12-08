"""Single tree lookups for the field inspector."""

from __future__ import annotations

from .canopy import exposure_at


def describe_tree(block, tree_id):
    return {
        "block": block.key,
        "tree": tree_id,
        "exposure": exposure_at(block, tree_id),
    }
