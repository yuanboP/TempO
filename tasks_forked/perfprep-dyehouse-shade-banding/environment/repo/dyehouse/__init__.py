"""Colour tooling for the dye house.

The public surface is deliberately small::

    from dyehouse import Bench, bench_for, Lot, match_recipe, sort_by_depth
"""

from .spectra import Bench, WAVELENGTHS, ILLUMINANTS
from .benches import bench_for
from .lots import Lot, flat_lot
from .matching import match_recipe, verify_batch
from .sorting import band_edges, label_band, sort_by_depth, relabel
from .calibration import white_point, report

__all__ = [
    "Bench", "WAVELENGTHS", "ILLUMINANTS", "bench_for", "Lot", "flat_lot",
    "match_recipe", "verify_batch", "band_edges", "label_band",
    "sort_by_depth", "relabel", "white_point", "report",
]
