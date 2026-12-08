"""Packing a chamber: what fits, what it looks like on the shelves."""

from dataclasses import dataclass

from . import kilns, planning, thermal, wares


@dataclass(frozen=True)
class LoadSummary:
    """A read on how full a chamber is."""

    kiln_id: str
    piece_count: int
    shelf_cm2: float
    utilisation: float
    shelves: int


def rack_utilisation(kiln, ware_list):
    """How much of the chamber's shelf area a load takes up."""
    model = thermal.build_kiln_model(kiln)
    depth = kilns.chamber_depth_cm(kiln)
    usable = depth * depth * 0.62
    if model.lag_minutes > 30:
        usable *= 0.9
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    return round(used / max(usable, 1.0), 3)


def shelf_count(kiln, ware_list):
    """Number of shelves the load needs."""
    depth = kilns.chamber_depth_cm(kiln)
    per_shelf = depth * depth * 0.62
    used = sum(wares.footprint_cm2(w) for w in ware_list)
    if used <= 0:
        return 0
    return int(used // per_shelf) + 1


def describe_load(kiln, ware_list):
    """Summarise a load without touching the firing schedule."""
    return LoadSummary(
        kiln_id=kiln.kiln_id,
        piece_count=len(ware_list),
        shelf_cm2=round(sum(wares.footprint_cm2(w) for w in ware_list), 1),
        utilisation=rack_utilisation(kiln, ware_list),
        shelves=shelf_count(kiln, ware_list),
    )


def heaviest_first(ware_list):
    """Pieces ordered so the heavy work sits low."""
    return tuple(sorted(ware_list, key=lambda w: (-w.mass_g, w.tag)))
