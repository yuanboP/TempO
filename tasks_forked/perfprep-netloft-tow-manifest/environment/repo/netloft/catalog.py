from netloft.loftboard import LoftBoard
from netloft.models import Rack


REQUIRED = (
    "rack_id",
    "mesh_mm",
    "twine",
    "holes",
    "tow_hole_limit",
    "tar_cured",
    "panels",
    "species",
    "loft_bay",
)


def racks_from_rows(rows):
    racks = {}
    for row in rows:
        missing = [key for key in REQUIRED if key not in row]
        if missing:
            raise ValueError(f"row missing {missing!r}")
        rack = Rack.from_record(row)
        racks[rack.rack_id] = rack
    return racks


def board_from_rows(rows):
    return LoftBoard(racks_from_rows(rows))
