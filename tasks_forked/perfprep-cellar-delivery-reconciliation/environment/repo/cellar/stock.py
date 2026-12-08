"""Stock level bookkeeping over the racked bottles."""

from .index import RackIndex, bottle_key, find_position, holds


def distinct_lots(bottles):
    """One bottle per distinct key, in first seen order."""
    seen = set()
    lots = []
    for bottle in bottles:
        key = bottle_key(bottle)
        if key in seen:
            continue
        seen.add(key)
        lots.append(bottle)
    return lots


def merge_shipment(cellar, shipment):
    """The cellar plus every shipment bottle that is not already racked."""
    racked = RackIndex(cellar)
    merged = list(cellar)
    for bottle in shipment:
        if bottle not in racked:
            merged.append(bottle)
    return merged


def missing_from(cellar, wishlist):
    """Wishlist bottles with no match on the racks."""
    racked = RackIndex(cellar)
    return [bottle for bottle in wishlist if bottle not in racked]


def positions_for(cellar, wanted):
    """Pair each wanted bottle with its position, ``None`` when absent."""
    racked = RackIndex(cellar)
    return [(bottle, racked.position_of(bottle)) for bottle in wanted]


def locate(cellar, bottle):
    """Where a single bottle sits on the racks, or ``None``."""
    return find_position(cellar, bottle)


def is_racked(cellar, bottle):
    """Whether a single bottle is on the racks at all."""
    return holds(cellar, bottle)
