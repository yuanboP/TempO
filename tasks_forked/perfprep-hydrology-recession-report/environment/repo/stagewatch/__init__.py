
"""stagewatch -- stage telemetry for a river gauge network."""

from .archive import Archive
from .crest import crest_table
from .floodmap import inundation_flags
from .memstore import MemoryBackend
from .ordering import distinct
from .rating import discharge_to_stage, stage_to_discharge
from .recession import baseflow_index, is_receding, recession_constant
from .series import Series
from .wire import Frame, GaugeLink, Reply

__all__ = [
    "Archive",
    "Frame",
    "GaugeLink",
    "MemoryBackend",
    "Reply",
    "Series",
    "baseflow_index",
    "crest_table",
    "discharge_to_stage",
    "distinct",
    "inundation_flags",
    "is_receding",
    "recession_constant",
    "stage_to_discharge",
]

__version__ = "0.7.2"
