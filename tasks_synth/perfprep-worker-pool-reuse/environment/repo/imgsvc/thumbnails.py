
"""Thumbnails."""


def name_for(size):
    """The file name a thumbnail size gets."""
    return f"thumb-{size}.png"


def largest(sizes):
    """The biggest size in a set."""
    return max(sizes)


def is_square(raster):
    return raster.width == raster.height
