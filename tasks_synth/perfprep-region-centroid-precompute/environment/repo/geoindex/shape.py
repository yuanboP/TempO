
"""Polygon geometry."""


def average_point(points):
    """The arithmetic mean of a sequence of points."""
    total_x = 0.0
    total_y = 0.0
    n = 0
    for x, y in points:
        total_x += x
        total_y += y
        n += 1
    if n == 0:
        raise ValueError("no points to average")
    return (total_x / n, total_y / n)


def centroid_of(polygon):
    """The centroid of a polygon."""
    return average_point(polygon)


def bbox_of(polygon):
    """The (min_x, min_y, max_x, max_y) box around a polygon."""
    if not polygon:
        raise ValueError("an empty polygon has no bounding box")
    xs = [x for x, _ in polygon]
    ys = [y for _, y in polygon]
    return (min(xs), min(ys), max(xs), max(ys))


def distance(a, b):
    """Straight-line distance between two points."""
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5
