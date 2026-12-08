"""loomworks -- drafting tools for shaft looms.

A draft is threading (which shaft each warp end passes through), a tie-up
(which shafts each treadle raises) and treadling (which treadle is pressed
for each pick).  Everything else in this package is derived from those three.
"""

from .drafts import Draft, DraftError, check_draft, straight_twill
from .compiler import ShedProgram, compile_draft
from .fabric import drawdown, cloth_colors, pick_face, pick_shed

__all__ = [
    "Draft",
    "DraftError",
    "check_draft",
    "straight_twill",
    "ShedProgram",
    "compile_draft",
    "drawdown",
    "cloth_colors",
    "pick_face",
    "pick_shed",
]

__version__ = "0.6.2"
