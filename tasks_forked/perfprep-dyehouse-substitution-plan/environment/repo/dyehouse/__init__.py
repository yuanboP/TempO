"""dyehouse -- match fabric lots to dye recipes."""

from .recipes import Recipe, Lot, RecipeBook, load_book
from .substrate import SUBSTRATES, absorption, bleed, known
from .gamut import Candidate, Gamut, compile_gamut, rank_shades, best_shade, project
from .tolerance import band_for, within
from .api import (
    shade_of,
    shortlist_for,
    shade_table,
    coverage_report,
    family_spread,
)
from . import samples

__all__ = [
    "Recipe",
    "Lot",
    "RecipeBook",
    "load_book",
    "SUBSTRATES",
    "absorption",
    "bleed",
    "known",
    "Candidate",
    "Gamut",
    "compile_gamut",
    "rank_shades",
    "best_shade",
    "project",
    "band_for",
    "within",
    "shade_of",
    "shortlist_for",
    "shade_table",
    "coverage_report",
    "family_spread",
    "samples",
]
