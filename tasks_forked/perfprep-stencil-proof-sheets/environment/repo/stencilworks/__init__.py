# stencilworks -- vinyl stencil cutting for a small sign shop.
#
# A cutting run turns panels of glyphs into marked beds that the plotter
# then follows.  The shop keeps a handful of beds in rotation; see
# stencilworks.beds for the rotation itself.

from .geometry import Glyph, Panel, panel_from_spec
from .beds import Bed, BedPool, SHOP_POOL, calibrate_grid
from .raster import rasterize, rasterize_onto, coverage_of

__all__ = [
    "Glyph",
    "Panel",
    "panel_from_spec",
    "Bed",
    "BedPool",
    "SHOP_POOL",
    "calibrate_grid",
    "rasterize",
    "rasterize_onto",
    "coverage_of",
]

__version__ = "0.6.2"
