"""parcelyard -- rule driven parcel sorting for a depot hall."""

from .depot import Assignment, Depot
from .manifest import Parcel, parse_manifest, total_weight
from .pattern import PatternError, PatternMatcher, compile_pattern, match_address, normalize_address
from .rules import SortRule, load_rules

__all__ = [
    "Assignment",
    "Depot",
    "Parcel",
    "PatternError",
    "PatternMatcher",
    "SortRule",
    "compile_pattern",
    "load_rules",
    "match_address",
    "normalize_address",
    "parse_manifest",
    "total_weight",
]

__version__ = "0.7.2"
