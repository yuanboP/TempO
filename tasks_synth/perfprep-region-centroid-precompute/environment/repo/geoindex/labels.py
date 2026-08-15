
"""Map labels."""

from .shape import average_point


class Anchors:
    """Where each region's label is pinned."""

    def __init__(self):
        self._by_name = {}

    def record(self, region):
        self._by_name[region.name] = average_point(region.polygon)
        return self._by_name[region.name]

    def of(self, region):
        return self._by_name[region.name]

    def named(self, name):
        return self._by_name[name]

    def __len__(self):
        return len(self._by_name)


def label_positions(atlas):
    """Where each region's label goes, in insertion order."""
    return [(region.name, atlas.anchors.of(region)) for region in atlas.regions]


def label_for(atlas, name):
    """The label position of one named region."""
    return atlas.anchors.named(name)
