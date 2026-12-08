"""A hung purchase: one set of blocks described by a reeving recipe."""

from __future__ import annotations

from blockloft.reeve import compile_reeve


class Purchase:
    def __init__(self, tag, recipe, station=None):
        if not tag or not isinstance(tag, str):
            raise ValueError("tag is required")
        self.tag = tag
        self.recipe = recipe
        self.station = station
        self.reeve = compile_reeve(recipe)

    def __repr__(self):
        return "Purchase(%r, %r)" % (self.tag, self.recipe)
