
"""The atlas."""

from .shape import distance


class UnknownRegion(KeyError):
    """Raised for a region name the atlas has never seen."""


class Atlas:
    """A collection of regions, in insertion order."""

    def __init__(self):
        self.regions = []
        self._by_name = {}

    def add(self, region):
        self.regions.append(region)
        self._by_name[region.name] = region
        return region

    def region_named(self, name):
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownRegion(name) from None

    def names(self):
        return [region.name for region in self.regions]

    def bounding_box_of_all(self):
        """The box around every region."""
        if not self.regions:
            return None
        boxes = [region.bbox for region in self.regions]
        return (
            min(b[0] for b in boxes),
            min(b[1] for b in boxes),
            max(b[2] for b in boxes),
            max(b[3] for b in boxes),
        )

    def containing(self, point):
        """Every region whose box contains this point, in insertion order."""
        return [region for region in self.regions if region.contains(point)]

    def span_between(self, first, second):
        """The distance between two named regions' bounding-box corners."""
        a = self.region_named(first).bbox
        b = self.region_named(second).bbox
        return distance((a[0], a[1]), (b[0], b[1]))
