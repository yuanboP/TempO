"""Freshwater stocking planner.

Turns a tank's litres and floor area plus a list of species into a review that
flags anything a keeper should look at before buying livestock.
"""

from .model import Entry, Finding, Plan, Preview, Review
from .plans import preview_addition, review_plan
from .catalog import describe_species, search_by_trait

__all__ = [
    "Entry",
    "Finding",
    "Plan",
    "Preview",
    "Review",
    "describe_species",
    "preview_addition",
    "review_plan",
    "search_by_trait",
]
