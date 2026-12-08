"""A loft clerk for ranking pipes, sizing bellows, and issuing voicing slips."""

from .pipes import Chest, Division, Gallery, Loft, Pipe, Rank, Stop
from .speech import load_for, rank_load, speech_pipe
from .walk import iter_pipes, walk_enclosures
from .bellows import reservoir_weight, rise_inches
from .tremulant import beat_rate, depth_mm
from .shutters import shade_angle
from .catalog import chapel_loft
from .slips import slip_title

__all__ = [
    "Chest",
    "Division",
    "Gallery",
    "Loft",
    "Pipe",
    "Rank",
    "Stop",
    "load_for",
    "rank_load",
    "speech_pipe",
    "iter_pipes",
    "walk_enclosures",
    "reservoir_weight",
    "rise_inches",
    "beat_rate",
    "depth_mm",
    "shade_angle",
    "chapel_loft",
    "slip_title",
]
