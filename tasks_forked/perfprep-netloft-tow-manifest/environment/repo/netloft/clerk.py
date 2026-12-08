from netloft.errors import UnknownRack
from netloft.racks import inspect_rack


def rack_slip(board, rack_id):
    rack = inspect_rack(board, rack_id)
    return {
        "rack_id": rack.rack_id,
        "mesh_mm": rack.mesh_mm,
        "twine": rack.twine,
        "holes": rack.holes,
        "ready_to_tow": rack.holes <= rack.tow_hole_limit and rack.tar_cured,
    }


def counter_slips(board, rack_ids):
    """Walk-up window: a skipper names racks one at a time."""
    slips = []
    for rid in rack_ids:
        try:
            slips.append(rack_slip(board, rid))
        except UnknownRack:
            continue
    return slips
