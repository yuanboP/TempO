
"""A region atlas."""

from .atlas import Atlas, UnknownRegion
from .region import Region
from .loader import load_atlas

__all__ = ["Atlas", "Region", "UnknownRegion", "load_atlas"]
