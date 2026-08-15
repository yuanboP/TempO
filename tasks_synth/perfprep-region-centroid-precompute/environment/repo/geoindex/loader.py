
"""Building an atlas from region definitions."""

from .atlas import Atlas
from .labels import Anchors
from .region import Region


def load_atlas(entries):
    """Build an atlas from (name, polygon) pairs."""
    atlas = Atlas()
    anchors = Anchors()
    for name, polygon in entries:
        region = Region(name, polygon)
        atlas.add(region)
        anchors.record(region)
    atlas.anchors = anchors
    return atlas
