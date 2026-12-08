"""Spectral bookkeeping for a pigment matching bench."""

from .swatch import Swatch, make_swatch, BAND_COUNT
from .normalize import spectral_signature, signature_table
from .compare import matches, sheen_gap
from .dedupe import unique_swatches, repeated_codes
from .groups import group_by_shade, shade_count

__all__ = [
    "Swatch",
    "make_swatch",
    "BAND_COUNT",
    "spectral_signature",
    "signature_table",
    "matches",
    "sheen_gap",
    "unique_swatches",
    "repeated_codes",
    "group_by_shade",
    "shade_count",
]
