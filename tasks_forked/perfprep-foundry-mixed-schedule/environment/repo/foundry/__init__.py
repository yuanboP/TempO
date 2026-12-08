"""Pour-floor control for a small investment-casting shop.

The package models one shift on one floor: alloy grades come out of the alloy
book, a crucible is charged to tap temperature, and moulds are poured off it.
"""

from .alloys import AlloySpec, UnknownGrade, grades, lookup
from .crucible import Crucible
from .floor import Foundry
from .jobs import cast_one
from .tickets import Casting, MouldTicket, normalise

__all__ = [
    "AlloySpec",
    "Casting",
    "Crucible",
    "Foundry",
    "MouldTicket",
    "UnknownGrade",
    "cast_one",
    "grades",
    "lookup",
    "normalise",
]

__version__ = "0.6.2"
