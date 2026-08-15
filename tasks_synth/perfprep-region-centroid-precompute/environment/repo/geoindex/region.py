
"""A region."""

from .shape import bbox_of


class Region:
    """One named region and its polygon."""

    def __init__(self, name, polygon):
        self.name = name
        self.polygon = list(polygon)
        self.bbox = bbox_of(self.polygon)

    def contains(self, point):
        """Whether a point falls inside this region's bounding box."""
        min_x, min_y, max_x, max_y = self.bbox
        x, y = point
        return min_x <= x <= max_x and min_y <= y <= max_y

    def __repr__(self):
        return f"Region({self.name!r})"
