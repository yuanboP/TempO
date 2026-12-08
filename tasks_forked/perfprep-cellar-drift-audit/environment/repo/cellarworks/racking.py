"""Rack planning: rotation order and settling estimates."""

from .racks import Rack

BASE_SETTLE_DAYS = 21


class RackPlanner:
    """Plans work against a rack using a settled view of the cellar."""

    def __init__(self, registry, snapshot):
        self.registry = registry
        self.snapshot = snapshot

    def refresh(self):
        self.snapshot = self.registry.snapshot()
        return self.snapshot

    def rotation_order(self, rack):
        ranked = []
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            ranked.append((code, profile.oak_index, profile.strength))
        ranked.sort(key=lambda row: (-row[1], -row[2], row[0]))
        return [row[0] for row in ranked]

    def settle_days(self, rack):
        out = {}
        for code in rack.codes:
            profile = self.snapshot.profile(code)
            if profile is None:
                continue
            curve = self.snapshot.curve(code)
            seasons = min(rack.seasons, len(curve))
            weight = sum(curve[:seasons]) + profile.residue
            out[code] = BASE_SETTLE_DAYS + int(weight * profile.oak_index)
        return out

    def aisle_label(self, rack):
        return "%s-%s" % (rack.aisle, rack.name)
