"""stratum -- core-sample logging for drilling programmes.

A *core* is a cylinder of rock pulled from a borehole. The lab reads each core
on a spectrometer bench and stratum turns those readings into a comparable
mineral profile, then uses those profiles to tidy up a log: drop repeats,
correlate sections between boreholes, and write the section notes.
"""

from .model import Core, Section
from .bench import run_panel
from .profiles import profile_index, profile_of, same_profile
from .dedupe import distinct_cores, drop_repeats
from .correlate import align_sections
from .report import describe

__all__ = [
    "Core",
    "Section",
    "run_panel",
    "profile_index",
    "profile_of",
    "same_profile",
    "distinct_cores",
    "drop_repeats",
    "align_sections",
    "describe",
]
