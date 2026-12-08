"""Value types for inlet assets and vacuum tickets."""

from typing import NamedTuple


class Inlet(NamedTuple):
    asset_id: str
    ward: str
    grate_type: str  # "curb", "grate", or "combo"
    depth_cm: int
    last_debris_kg: float


class CleanRecord(NamedTuple):
    asset_id: str
    debris_kg: float
    vacuum_kpa: float
    operator: str = ""
    truck: str = ""
    pass_no: int = 1
