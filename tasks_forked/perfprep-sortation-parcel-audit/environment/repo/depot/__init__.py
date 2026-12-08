"""Sortation depot: rule-driven lane assignment for inbound parcels."""

from .parcels import Parcel, SERVICE_CLASSES, normalise_postcode
from .rules import Rule, RuleSet, build_matcher
from .yard import Yard, demo_yard
from .profiles import ruleset_for
from .lanes import assign_lane, sort_batch, lane_loads
from .reports import manifest, exception_list

__all__ = [
    "Parcel",
    "SERVICE_CLASSES",
    "normalise_postcode",
    "Rule",
    "RuleSet",
    "build_matcher",
    "Yard",
    "demo_yard",
    "ruleset_for",
    "assign_lane",
    "sort_batch",
    "lane_loads",
    "manifest",
    "exception_list",
]
