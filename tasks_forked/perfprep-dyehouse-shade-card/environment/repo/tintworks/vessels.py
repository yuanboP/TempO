"""Dye vessels.

Every vessel carries a stir profile: the wake pattern the paddle leaves at
each of its measured points. The profile depends only on the vessel's
capacity, and it is what turns a load into a reading.
"""

DEFAULT_CAPACITY_ML = 4500
PROFILE_POINTS = 64
STIR_PASSES = 512


def stir_profile(capacity_ml):
    """Wake pattern for a vessel of `capacity_ml`."""
    seed = (capacity_ml * 2654435761) % 4294967291
    points = []
    for i in range(PROFILE_POINTS):
        acc = seed + i
        for _ in range(STIR_PASSES):
            acc = (acc * 1103515245 + 12345) % 2147483647
        points.append(acc % 1000)
    return tuple(points)


class Vessel:
    """A vessel on the floor. Charge it, read it, reset it, charge it again."""

    def __init__(self, capacity_ml, profile):
        self.capacity_ml = capacity_ml
        self.profile = profile
        self._load = 0
        self._turns = 0

    def reset(self):
        """Empty the vessel."""
        self._load = 0
        self._turns = 0

    def charge(self, units):
        """Add `units` of pigment strength to the vessel."""
        if units < 0:
            raise ValueError("cannot charge a negative amount")
        self._load += units
        self._turns += 1

    def draw(self):
        """Read the vessel as it stands."""
        point = self.profile[self._turns % len(self.profile)]
        return (self._load * 31 + point) % 100000

    @property
    def load(self):
        return self._load

    @property
    def turns(self):
        return self._turns


def forge_vessel(capacity_ml=DEFAULT_CAPACITY_ML):
    """A vessel of `capacity_ml`, ready for the floor."""
    return Vessel(capacity_ml, stir_profile(capacity_ml))
