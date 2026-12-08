"""cadastre -- zoning overlays over a parcel roll."""

from .masks import Mask, MaskError, build_mask, explain, format_trace, matches
from .overlays import Overlay, Tally, UnknownOverlay, ZoningIndex, register_from_rows
from .parcels import Parcel, RollError, load_roll, parse_parcel

__all__ = [
    "Mask",
    "MaskError",
    "Overlay",
    "Parcel",
    "RollError",
    "Tally",
    "UnknownOverlay",
    "ZoningIndex",
    "build_mask",
    "explain",
    "format_trace",
    "load_roll",
    "matches",
    "parse_parcel",
    "register_from_rows",
]
