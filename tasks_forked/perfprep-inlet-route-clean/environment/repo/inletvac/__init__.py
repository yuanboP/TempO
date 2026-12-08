"""Municipal catch-basin vacuum operations.

Field crews hold an `OpsShift` (truck + primed boom) and pull debris from
inlets. Walk-in citizen complaints go through `clean_inlet`.
"""

from inletvac.types import Inlet, CleanRecord
from inletvac.circuit import VacuumCircuit
from inletvac.shift import OpsShift
from inletvac.roster import Catalog
from inletvac.oneshot import clean_inlet

__all__ = [
    "Inlet",
    "CleanRecord",
    "VacuumCircuit",
    "OpsShift",
    "Catalog",
    "clean_inlet",
]
