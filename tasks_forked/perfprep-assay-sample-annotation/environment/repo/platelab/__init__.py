"""platelab -- microplate layouts and sample-series reduction."""

from .wells import ROW_LETTERS, Well, well_positions, position_of, reagent_of
from .plate import PlateLayout, build_layout
from .series import Sample

__version__ = "0.7.2"

__all__ = [
    "ROW_LETTERS",
    "Well",
    "well_positions",
    "position_of",
    "reagent_of",
    "PlateLayout",
    "build_layout",
    "Sample",
]
