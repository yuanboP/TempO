
"""The ownership path."""

from .regions import Outside


def owner_at(atlas, point):
    """Who owns the ground under a point."""
    return atlas.locate(point).owner


def parcel_at(atlas, point):
    """The name of the smallest region holding a point."""
    return atlas.locate(point).name


def owned_by(atlas, points, owner):
    """Which of these points that owner holds, in the order given."""
    out = []
    for point in points:
        try:
            if atlas.locate(point).owner == owner:
                out.append(point)
        except Outside:
            continue
    return out
