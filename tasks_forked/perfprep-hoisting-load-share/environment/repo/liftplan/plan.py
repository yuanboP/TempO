"""A lift plan: one assembly, one rig, one hook."""

from .crates import walk
from .rollup import build_rollup


class LiftPlan:
    """An assembly booked against a rig of a given capacity."""

    def __init__(self, root, rig_capacity_kg=8000.0, site="yard"):
        self.root = root
        self.rig_capacity_kg = rig_capacity_kg
        self.site = site
        self._rollup = None

    @property
    def rollup(self):
        """Mass figures for this plan's assembly."""
        if self._rollup is None:
            self._rollup = build_rollup(self.root)
        return self._rollup

    def crates(self):
        return list(walk(self.root))

    def gross_kg(self):
        return self.rollup.entry(self.root.tag).rolled_kg

    def headroom_kg(self):
        return self.rig_capacity_kg - self.gross_kg()

    def over_capacity(self):
        return self.headroom_kg() < 0

    def deepest(self):
        return max(self.rollup.entry(t).depth for t in self.rollup.tags())
