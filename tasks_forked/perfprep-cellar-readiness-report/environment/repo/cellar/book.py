"""The cellar book: the working handle on one physical cellar."""

from .profiles import known_varietals, load_varietal_profile


class CellarBook:
    """One cellar's zones, plus the profiles it has resolved so far."""

    def __init__(self, name, zones=None):
        self.name = name
        self.zones = dict(zones or {"cool": 120, "deep": 240})
        self._profiles = {}

    def profile_for(self, varietal):
        """The profile of *varietal* as this book sees it."""
        profile = self._profiles.get(varietal)
        if profile is None:
            profile = load_varietal_profile(varietal)
            self._profiles[varietal] = profile
        return profile

    def catalogue(self):
        """Every varietal this book can shelve."""
        return known_varietals()

    def capacity(self, zone):
        return self.zones.get(zone, 0)

    def __repr__(self):
        return "CellarBook(%r)" % self.name
