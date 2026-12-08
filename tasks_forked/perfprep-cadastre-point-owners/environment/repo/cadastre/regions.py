
"""Regions."""


class Outside(LookupError):
    """Raised for a point no region holds."""


class Region:
    """One region: an extent on the survey line, an owner, and nested sub-regions.

    The extent is held privately; `contains` is how anything asks about it.
    """

    def __init__(self, name, lo, hi, owner):
        self.name = name
        self._lo = lo
        self._hi = hi
        self.owner = owner
        self.children = []

    def nest(self, region):
        self.children.append(region)
        return region

    def contains(self, point):
        """Whether this region's extent holds a point."""
        return self._lo <= point < self._hi

    def width(self):
        return self._hi - self._lo

    def __repr__(self):
        return f"Region({self.name!r})"
